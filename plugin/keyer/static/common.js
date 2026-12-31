// SPDX-FileCopyrightText: 2026 Dominik Zipperle
// SPDX-License-Identifier: GPL-3.0-or-later

// Shared by the control page and the output page.
'use strict';

const KeyerLink = {
  sockets: new Set(),  // the open websockets

  // Calls onState with {look, live} after every change. OpenLP's websockets say when something changed.
  // The regular poll covers a lost socket. onOnline reports whether OpenLP answers.
  watch(onState, onOnline) {
    let running = false;
    let again = false;
    let timer = null;
    let lastAnswer = Date.now();
    const refresh = async () => {
      if (running) { again = true; return; }
      running = true;
      clearTimeout(timer);
      do {
        again = false;
        try {
          const response = await fetch('/keyer/api/state', {cache: 'no-store', signal: AbortSignal.timeout(3000)});
          if (!response.ok) throw new Error(response.status);
          const state = await response.json();
          // After a network outage or sleep, a websocket can be dead without the browser noticing. OpenLP drops a
          // silent one after 40 seconds at most, so open new ones after any longer gap.
          if (Date.now() - lastAnswer > 15000) [...this.sockets].forEach((socket) => socket.replace());
          lastAnswer = Date.now();
          onOnline(true);
          onState(state);
        } catch (error) {
          onOnline(false);
        }
      } while (again);
      running = false;
      timer = setTimeout(refresh, 1000);
    };
    refresh();
    this.openSocket('/', refresh);
    this.openSocket('/messages', (message) => { if (message.plugin === 'keyer') refresh(); });
  },

  async openSocket(path, onMessage) {
    const retry = () => setTimeout(() => this.openSocket(path, onMessage), 2000);
    try {
      const system = await (await fetch('/api/v2/core/system', {cache: 'no-store'})).json();
      const socket = new WebSocket(`ws://${location.hostname}:${system.websocket_port}${path}`);
      socket.binaryType = 'arraybuffer';
      socket.onmessage = (event) => {
        const text = typeof event.data === 'string' ? event.data : new TextDecoder().decode(event.data);
        onMessage(JSON.parse(text));
      };
      socket.replace = () => {
        this.sockets.delete(socket);
        socket.onmessage = socket.onclose = null;  // closing a dead websocket can take a minute, so do not wait for it
        socket.close();
        this.openSocket(path, onMessage);
      };
      this.sockets.add(socket);
      socket.onclose = () => {
        this.sockets.delete(socket);
        retry();
      };
    } catch (error) {
      retry();
    }
  }
};
