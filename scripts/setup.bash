#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
mkdir -p fonts
cd fonts

fetch() {
    if [[ ! -f "$1" ]]; then
        curl -fsSL --retry 3 "$2" -o "$1.part"
        mv "$1.part" "$1"
    fi
    echo "$3  $1" | sha256sum -c -
}

adobe=https://raw.githubusercontent.com/adobe-fonts/source-han-sans/2.005R
fetch SourceHanSans-Regular.otf "$adobe/OTF/Japanese/SourceHanSans-Regular.otf" 6fe3b72967986ccdef600128752d1ade57c13c68129a548cdebe4c7d3c0f8543
fetch Han.txt "$adobe/LICENSE.txt" fcac737e761ec63dbfbdce11030a1780161920d80315edba9c8beff1c2bac5a2
fetch var.zip https://github.com/githubnext/monaspace/releases/download/v1.400/monaspace-variable-v1.400.zip b69a7f2a3c455c89dcb6cc23b61bb3fb8beecba728ccdebeccd80577e58de0c8
fetch Mono.txt https://raw.githubusercontent.com/githubnext/monaspace/v1.400/LICENSE 0e84e5f7dd6f05e74a00f2fb828ca43e489d954f5509ff0fa439ea18c0d35fe9
fetch julia.zip https://github.com/cormullion/juliamono/releases/download/v0.63.2/JuliaMono-ttf.zip bc7140ccf1cbd84ee66a4c00a41628ee0a531a241e521773bad25a10c5066795
unzip -jo var.zip '*Var.ttf'
unzip -o julia.zip JuliaMono-Regular.ttf JuliaMono-Bold.ttf LICENSE
fetch SourceHanSans-Bold.otf "$adobe/OTF/Japanese/SourceHanSans-Bold.otf" 371a9376a7c4293cfc7dcd9b09ea29084ceb71abea494350b6d3d8825bb71700
serif=https://raw.githubusercontent.com/adobe-fonts/source-han-serif/2.003R
fetch SourceHanSerif-Regular.otf "$serif/OTF/Japanese/SourceHanSerif-Regular.otf" 066dfd35dbcb96f953ebd72eb182169c3cec6b7c0f18be22f1b6e3936ac6ac20
fetch SourceHanSerif-Bold.otf "$serif/OTF/Japanese/SourceHanSerif-Bold.otf" ae6cdb0ede937fb1fec5371d352569b7f0c39e3532b0337e1cd0ee0397571467
fetch HanSerif.txt "$serif/LICENSE.txt" 9ff5bb567e1b92c801fc1069e5fbf992ff8efccacb9db94e5959a5b3ba9bb903
stick=https://raw.githubusercontent.com/fontworks-fonts/Stick/069a1101e3fd51e60205710157f8b6a996ffea61
fetch Stick.ttf "$stick/fonts/ttf/Stick-Regular.ttf" 050f2772d198926d2b2a0719ccbacc53f8139ab488df91c139acad0073ae40c5
fetch Stick.txt "$stick/OFL.txt" 35187dd015d0c0006d57f99815fb3f81304c4445f04c3fa35bc533a7a4b00676
maru=https://raw.githubusercontent.com/google/fonts/99c71a05dd6b9e1224bd42d3ecef52ad91f72f65/ofl/zenmarugothic
fetch ZenMaruGothic-Regular.ttf "$maru/ZenMaruGothic-Regular.ttf" a0c0b53543e0993ae2225e629c833f3d51495ad31720694ff112ce4ce11111ef
fetch ZenMaruGothic-Bold.ttf "$maru/ZenMaruGothic-Bold.ttf" fe24426b9c8b5523a0146a8235c8674eccf0493af354a53ec895c3596d9eb745
fetch ZenMaru.txt "$maru/OFL.txt" 2a20cf7ce1909d8ee1e949095d340f7d7656705f7c810a2d6faf56800ad0cb3d
fetch nerd.zip https://github.com/ryanoasis/nerd-fonts/releases/download/v3.5.1/NerdFontsSymbolsOnly.zip fdca3682534f6f65e1ccb2345b0362ccf67d9b8eca7c8025330946e93e2473bc
unzip -o nerd.zip SymbolsNerdFontMono-Regular.ttf
unzip -p nerd.zip LICENSE > Nerd.txt
