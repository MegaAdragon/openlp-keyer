# SPDX-FileCopyrightText: 2026 Dominik Zipperle
# SPDX-License-Identifier: GPL-3.0-or-later
"""
OpenLP add-on: the current text on a green background, as a key source for a video mixer such as a Blackmagic ATEM.

OpenLP loads this from <data folder>/contrib/plugins/keyer/. It adds these pages to OpenLP's own web server:

    /keyer/         the control page for the operator
    /keyer/output   the page to show full screen on the video output that goes to the mixer
"""
import logging
import socket
from pathlib import Path

from flask import Blueprint, Response, jsonify, request, send_from_directory
from PyQt5 import QtCore, QtGui

from openlp.core.api import app
from openlp.core.api.lib import login_required
from openlp.core.api.websockets import WebSocketMessage, websocket_send_message
from openlp.core.common.enum import PluginStatus
from openlp.core.common.i18n import LanguageManager
from openlp.core.common.registry import Registry
from openlp.core.common.settings import Settings
from openlp.core.lib.plugin import Plugin, StringContent
from openlp.core.lib.ui import create_action
from openlp.core.state import State
from openlp.core.ui.icons import UiIcons

from .look import Look
from .text import Text

log = logging.getLogger(__name__)

STATIC_PATH = Path(__file__).resolve().parent / 'static'

look = Look(save=lambda values: Registry().get('settings').setValue('keyer/look', values))
text = Text()
fonts = []
NO_TEXT = {'text': '', 'footer': '', 'first': True}
live_text = dict(NO_TEXT)  # only KeyerPlugin.take_live_text changes this
keyer_views = Blueprint('keyer', __name__)


def _live():
    """
    The text that is live right now. Images, presentations and videos have no text for the keyer.
    """
    controller = Registry().get('live_controller')
    item = controller.service_item
    blank = any(button.isChecked() for button in
                (controller.blank_screen, controller.theme_screen, controller.desktop_screen))
    return {**(live_text if item and item.is_text() else NO_TEXT), 'blank': blank}


def _publish(values):
    """Tell every open page about the new look, and return it to the caller."""
    websocket_send_message(WebSocketMessage(plugin='keyer', key='look', value=values))
    return jsonify({'look': values})


@keyer_views.route('/keyer/')
def control_page():
    return send_from_directory(str(STATIC_PATH), 'control.html', max_age=0)


@keyer_views.route('/keyer/output')
def output_page():
    return send_from_directory(str(STATIC_PATH), 'output.html', max_age=0)


@keyer_views.route('/keyer/text.js')
def text_script():
    return Response(text.script(), mimetype='text/javascript', headers={'Cache-Control': 'no-store'})


@keyer_views.route('/keyer/static/<file>')
def static_file(file):
    return send_from_directory(str(STATIC_PATH), file, max_age=0)


@keyer_views.route('/keyer/api/state')
def get_state():
    return jsonify({'look': look.snapshot(), 'live': _live()})


@keyer_views.route('/keyer/api/info')
def get_info():
    """What the control page needs once: the fonts, and the address other devices use to reach this computer."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            probe.connect(('10.255.255.255', 1))  # sends nothing
            address = probe.getsockname()[0]
        except OSError:
            address = None
    return jsonify({'fonts': fonts, 'address': address})


@keyer_views.route('/keyer/api/look', methods=['POST'])
@login_required
def set_look():
    try:
        return _publish(look.update(request.get_json(silent=True)))
    except (ValueError, TypeError) as error:
        return jsonify({'error': str(error)}), 400


@keyer_views.route('/keyer/api/reset', methods=['POST'])
@login_required
def reset_look():
    return _publish(look.reset())


# This has to happen before OpenLP's web server answers its first request, so do it on import.
app.register_blueprint(keyer_views)
Settings.extend_default_settings({'keyer/status': PluginStatus.Active, 'keyer/look': {}})


class KeyerPlugin(Plugin):
    """
    Adds the pages above and a menu entry that opens the control page.
    """
    def __init__(self):
        # Before the parent, which already asks for the name of the add-on
        text.load(LanguageManager.get_language())
        super().__init__('keyer', version='0.1')
        self.weight = -10
        self.icon = UiIcons().desktop
        self.icon_path = self.icon
        look.load(Registry().get('settings').value('keyer/look'))
        # A leading dot marks fonts that macOS keeps for itself
        fonts[:] = [name for name in QtGui.QFontDatabase().families() if not name.startswith('.')]
        State().add_service('keyer', self.weight, is_plugin=True)
        State().update_pre_conditions('keyer', self.check_pre_conditions())

    def add_tools_menu_item(self, tools_menu):
        self.open_action = create_action(tools_menu, 'keyerOpen', text=text['menu'], visible=self.is_active(),
                                         statustip=text['menu_hint'],
                                         triggers=self.on_open_triggered)
        tools_menu.addAction(self.open_action)

    def initialise(self):
        super().initialise()
        self.open_action.setVisible(True)
        self.live_controller.slidecontroller_changed.connect(self.take_live_text)
        self.take_live_text()

    def finalise(self):
        self.live_controller.slidecontroller_changed.disconnect(self.take_live_text)
        live_text.update(NO_TEXT)
        self.open_action.setVisible(False)
        super().finalise()

    def take_live_text(self):
        """
        Copy the live slide for the web server. Its threads must not read the slides themselves: that can make OpenLP
        render them outside the main thread, and the selected row is 0 for a moment during every change.
        """
        item = self.live_controller.service_item
        row = self.live_controller.selected_row or 0
        new = dict(NO_TEXT)
        if item and item.is_text() and row < len(item.display_slides):
            new = {'text': item.display_slides[row]['text'], 'footer': item.rendered_slides[row]['footer'] or '',
                   'first': row == 0}
        live_text.update(new)

    def on_open_triggered(self):
        port = Registry().get('settings').value('api/port')
        QtGui.QDesktopServices.openUrl(QtCore.QUrl('http://localhost:{port}/keyer/'.format(port=port)))

    def set_plugin_text_strings(self):
        self.text_strings[StringContent.Name] = {'singular': text['menu'], 'plural': text['menu']}
        self.text_strings[StringContent.VisibleName] = {'title': text['menu']}

    @staticmethod
    def about():
        return '<strong>{menu}</strong><br />{about}'.format(menu=text['menu'], about=text['about'])
