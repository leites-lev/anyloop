#!/usr/bin/env bash
# Set up anyloop on Ubuntu or Debian (64-bit Intel/AMD). As your normal user:
#   bash Setup/setup_anyloop.sh
# On a desktop this opens the setup wizard (setup_wizard.py), which runs this
# script again with --install, --build and --calibrate. Without one (e.g. SSH) it does
# the first two as plain text, and tells you how to calibrate.
#
# This file also works alone: it then downloads the full repo first, to
# ~/anyloop_levfork/anyloop or the folder you give:
#   bash setup_anyloop.sh [FOLDER]
# Only --calibrate drives the DAC, and the wizard asks first.
set -Eeuo pipefail
[[ $(uname -m) == x86_64 && $EUID != 0 ]] || { echo 'Use 64-bit Intel/AMD Linux, not as root.'; exit 1; }

# ---- Helpers ----
fail() {
  ((BASH_SUBSHELL == 0)) || exit 1    # the main script reports it, once
  echo "Setup stopped: $1" >&2
  exit 1
}
step() {    # step PERCENT MESSAGE; the wizard reads the @@ lines
  if [[ -n ${ANYLOOP_WIZARD:-} ]]; then echo "@@ $1 $2"; else echo "== $2"; fi
}
sudo() {    # the wizard asks for the password in a window
  if [[ -n ${ANYLOOP_WIZARD:-} ]]; then command sudo -A "$@"; else command sudo "$@"; fi
}
trap 'fail "error at line $LINENO"' ERR

# Install only the packages that are missing. Naming one that is already here
# would upgrade it, and on a partly updated system that can make apt remove
# other programs. --no-remove makes apt stop instead of removing anything.
install_missing() {
  local package missing=()
  for package in "$@"; do
    [[ $(dpkg-query -W -f='${db:Status-Status}' "$package" 2>/dev/null) == installed ]] || missing+=("$package")
  done
  if ((${#missing[@]} == 0)); then echo 'Already installed.'; return; fi
  echo "Installing: ${missing[*]}"
  sudo apt-get update
  sudo apt-get install -y --no-remove "${missing[@]}" ||
    fail "apt could not install these without removing other packages, or failed: ${missing[*]}"
}

# ---- Running alone: download the full repo, then hand over to its own copy ----
repo=${ANYLOOP_REPO:-https://github.com/leites-lev/anyloop.git}
here=$(cd "$(dirname "${BASH_SOURCE[0]:-.}")/.." && pwd)
if [[ ! -f $here/devices/fsp.c || ! -f $here/Setup/setup_wizard.py ]]; then
  folder=${1:-$HOME/anyloop_levfork/anyloop}
  if [[ -e $folder ]]; then
    echo "Using the anyloop already in $folder"
  else
    install_missing git
    echo "Downloading anyloop to $folder"
    mkdir -p "$(dirname "$folder")"
    # a temporary name first, so a broken download is never mistaken for the repo
    partial=$(mktemp -d "$folder.partial-XXXXXX")
    git clone "$repo" "$partial"
    chmod 755 "$partial"
    mv -T "$partial" "$folder"
  fi
  [[ -f $folder/devices/fsp.c ]] || fail "$folder is a different anyloop. Give another folder: bash setup_anyloop.sh FOLDER"
  [[ -f $folder/Setup/setup_wizard.py ]] || fail "$folder is an older version. Update it with: git -C $folder pull --ff-only"
  exec bash "$folder/Setup/setup_anyloop.sh"
fi
cd "$here"

# ---- Install ----
install_software() {
  step 10 'Installing build tools and libraries'
  install_missing build-essential meson ninja-build pkg-config curl unzip bzip2 pciutils \
    libjson-c-dev libgsl-dev libusb-1.0-0-dev poppler-utils \
    python3 python3-numpy python3-scipy python3-matplotlib

  step 50 'Installing the ZWO camera library'
  download=$(mktemp -d)
  curl -fL --retry 3 'https://dl.zwoastro.com/software?app=DeveloperCameraSdk&platform=linux&region=Overseas' -o "$download/zwo.zip"
  unzip -q "$download/zwo.zip" '*ASI_linux_mac_SDK*.tar.bz2' -d "$download"
  tar -xjf "$download"/ASI_Camera_SDK/ASI_linux_mac_SDK*.tar.bz2 -C "$download"
  sdk=$(dirname "$(find "$download" -name asi.rules -print -quit)")
  sudo cp -a "$sdk"/x64/libASICamera2.so* /usr/local/lib/
  sudo install -m 644 "$sdk/asi.rules" /etc/udev/rules.d/99-asi.rules
  rm -rf -- "$download"    # 215 MB, and /tmp is often held in memory
  sudo ldconfig
  sudo udevadm control --reload-rules
  sudo udevadm trigger --action=add --subsystem-match=usb --attr-match=idVendor=03c3    # apply to connected cameras
  sudo udevadm settle
  step 100 'Installed'
}

# ---- Build ----
build_anyloop() {    # build_anyloop CARD DAC CAMERA; an empty one is chosen later
  local card=$1 dac=$2 camera=$3
  step 10 'Pointing the build and the configs at this folder'
  sed -i "s|^asi_sdk_dir = .*|asi_sdk_dir = '/usr/local/lib'|" meson.build
  grep -rlZ --include='*.json' 'file:.*/asi_source.so' contrib |
    xargs -0 sed -i "s|file:[^\"]*/asi_source.so|file:$PWD/build/asi_source.so|"

  step 30 'Building'
  if [[ -e build ]]; then mv build "build-old-$(date +%Y%m%d-%H%M%S)"; fi
  meson setup build
  meson compile -C build
  [[ -f build/asi_source.so ]] || fail 'the camera plugin was not built'
  step 75 'Testing'
  meson test -C build --print-errorlogs

  step 90 'Saving the hardware choices'
  if [[ -n $dac ]]; then bash choose_dac.sh "$dac"
  else echo 'Choose the DAC later: bash choose_dac.sh'; fi
  if [[ -n $card ]]; then bash choose_pcie.sh "$card"
  else echo 'Choose the PCIe card later: bash choose_pcie.sh'; fi
  if [[ -n $camera ]]; then bash choose_camera.sh "$camera"
  else echo 'Choose the camera later: bash choose_camera.sh'; fi

  step 100 'Done'
  if [[ -r /sys/kernel/security/lockdown ]] && ! grep -qF '[none]' /sys/kernel/security/lockdown; then
    echo 'WARNING: the DAC needs kernel lockdown off. Turn off Secure Boot in the BIOS.'
  fi
  echo "Setup finished. Steering stays off until you check the DAC voltages and run: bash $PWD/calibrate.sh"
}

# ---- Start ----
case ${1:-} in
  --install) install_software ;;
  --build) build_anyloop "${2:-}" "${3:-}" "${4:-}" ;;
  --calibrate) exec bash calibrate.sh "$2" --wizard "$3" ;;
  '')
    if [[ -n ${DISPLAY:-}${WAYLAND_DISPLAY:-} ]]; then
      install_missing python3 python3-tk
      trap - ERR
      exec python3 Setup/setup_wizard.py
    fi
    install_software
    build_anyloop '' '' '' ;;
  *) echo 'Usage: bash Setup/setup_anyloop.sh'; exit 1 ;;
esac
