# OpenLP Keyer Output

An [OpenLP](https://openlp.org) add-on that shows the current text on a green page, so a video mixer can lay it over the
camera picture. Size, position and look can be changed live.

![Control page with a preview of the text on green](docs/control-page.jpg)

## Requirements

- OpenLP 3.1 (only tested on macOS)
- A video mixer with a chroma key, such as a Blackmagic ATEM
- A computer with a free video output to the mixer and a browser, in the same network as OpenLP

## Install

1. Download this repository as a ZIP file (**Code > Download ZIP**) and unpack it, or clone it:

   ```bash
   git clone https://github.com/MegaAdragon/openlp-keyer.git
   ```

2. Quit OpenLP and install the add-on:
   - **macOS:** run `sh install.sh` in the downloaded folder, as the user who runs OpenLP.
   - **Other systems, or without the script:** copy the folder `plugin/keyer` into OpenLP's plugin folder. Create the
     plugin folder if it does not exist.

     | System  | Plugin folder                                                |
     |---------|--------------------------------------------------------------|
     | macOS   | `~/Library/Application Support/openlp/Data/contrib/plugins`  |
     | Windows | `%APPDATA%\openlp\data\contrib\plugins`                      |
     | Linux   | `~/.local/share/openlp/contrib/plugins`                      |

3. Start OpenLP.

To update a clone on macOS, quit OpenLP and run `sh install.sh` again. It gets the newest version first. Otherwise download
the add-on again and repeat the steps above.

## Use

1. In OpenLP, open **Tools > Keyer Output**. This control page sets the look and shows the address of the green page.
2. Open that address (`http://<openlp-address>:4316/keyer/output`) full screen on the video output to the mixer.
   Turn off sleep and the screen saver on that computer. A font you choose must be installed there too.
3. On the mixer, set up a chroma key with that input.

Songs, Bible verses and custom slides appear by themselves. For images, presentations and videos the page stays green.

The add-on follows OpenLP's language and comes in English and German. For another language, translate a copy of
[en.json](plugin/keyer/i18n/en.json) in the downloaded folder and install the add-on again.

## License

Copyright 2026 Dominik Zipperle. Licensed under the [GNU General Public License](LICENSE), version 3 or later.
