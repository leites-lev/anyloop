#!/usr/bin/env bash
# Set up anyloop on Ubuntu or Debian (64-bit Intel/AMD). As your normal user:
#   bash Setup/setup_anyloop.sh
# Nothing here drives the DAC.
set -Eeuo pipefail
cd "$(dirname "$0")/.."    # the anyloop folder
[[ $(uname -m) == x86_64 && $EUID != 0 ]] || { echo 'Use 64-bit Intel/AMD Linux, not as root.'; exit 1; }

# ---- Helpers: a setup window on a desktop, plain text without one (e.g. SSH) ----
has_window() { [[ -n ${DISPLAY:-}${WAYLAND_DISPLAY:-} ]]; }
fail() {
  ((BASH_SUBSHELL == 0)) || exit 1    # the main script reports it, once
  echo "Setup stopped: $1" >&2
  if has_window; then zenity --error --text="Setup stopped. The terminal shows why." || true; fi
  exit 1
}
step() {    # step PERCENT MESSAGE
  echo "== $2"
  printf '%s\n# %s\n' "$1" "$2" >&3 2>/dev/null || true
}
trap 'fail "error at line $LINENO"' ERR
trap '' PIPE    # closing the progress window must not stop the setup
exec 3>/dev/null
progress_window() {
  if has_window; then
    exec 3> >(zenity --progress --title='Anyloop setup' --width=600 --auto-close --no-cancel || true)
  fi
}

# ---- Install ----
sudo apt-get update
sudo apt-get install -y zenity
progress_window
step 10 'Installing build tools and libraries'
sudo apt-get install -y build-essential meson ninja-build pkg-config curl unzip bzip2 pciutils \
  libjson-c-dev libgsl-dev libusb-1.0-0-dev poppler-utils \
  python3 python3-numpy python3-scipy python3-matplotlib

step 50 'Installing the ZWO camera library'
download=$(mktemp -d)    # kept afterwards
curl -fL --retry 3 'https://dl.zwoastro.com/software?app=DeveloperCameraSdk&platform=linux&region=Overseas' -o "$download/zwo.zip"
unzip -q "$download/zwo.zip" '*ASI_linux_mac_SDK*.tar.bz2' -d "$download"
tar -xjf "$download"/ASI_Camera_SDK/ASI_linux_mac_SDK*.tar.bz2 -C "$download"
sdk=$(dirname "$(find "$download" -name asi.rules -print -quit)")
sudo cp -a "$sdk"/x64/libASICamera2.so* /usr/local/lib/
sudo install -m 644 "$sdk/asi.rules" /etc/udev/rules.d/99-asi.rules
sudo ldconfig
sudo udevadm control --reload-rules
sudo udevadm trigger --action=add --subsystem-match=usb --attr-match=idVendor=03c3    # apply to connected cameras
sudo udevadm settle
step 100 'Looking for hardware'    # closes the first progress window

# ---- Choose the hardware ----
cards=$(lspci -Dd ::0701 | paste -sd '|')    # 0701 = parallel port
cameras=$(python3 contrib/camera_pcie_hardware/list_cameras.py | paste -sd '|')
card='' dac='' camera=''
if has_window; then
  # Ask again until every menu has been used.
  until [[ $card == *[[:alnum:]]* && $dac == *channel && $camera == *[[:alnum:]]* ]]; do
    answers=$(zenity --forms --title='Anyloop setup' --width=600 --separator='|' \
      --text='Choose the hardware on this bench.' \
      --add-combo='PCIe card' --combo-values="${cards:-None connected}" \
      --add-combo='DAC' --combo-values='4channel|2channel' \
      --add-combo='Camera' --combo-values="${cameras:-None connected}") || { echo 'Cancelled.'; exit 0; }
    IFS='|' read -r card dac camera <<< "$answers"
  done
fi

# ---- Build ----
progress_window
step 10 'Pointing the build and the configs at this folder'
sed -i "s|^asi_sdk_dir = .*|asi_sdk_dir = '/usr/local/lib'|" meson.build
grep -rlZ --include='*.json' 'file:.*/asi_source.so' contrib |
  xargs -0 sed -i "s|file:[^\"]*/asi_source.so|file:$PWD/build/asi_source.so|"

step 30 'Building and testing'
if [[ -e build ]]; then mv build "build-old-$(date +%Y%m%d-%H%M%S)"; fi
meson setup build
meson compile -C build
[[ -f build/asi_source.so ]] || fail 'the camera plugin was not built'
meson test -C build --print-errorlogs

step 90 'Saving the hardware choices'
bash choose_dac.sh "$dac" || echo 'Choose the DAC later: bash choose_dac.sh'
if [[ -n $cards ]]; then bash choose_pcie.sh "$card" || echo 'Choose the card later: bash choose_pcie.sh'
else echo 'No PCIe card connected. Later: bash choose_pcie.sh'; fi
if [[ -n $cameras ]]; then bash choose_camera.sh "$camera" || echo 'Choose the camera later: bash choose_camera.sh'
else echo 'No camera connected. Later: bash choose_camera.sh'; fi

step 100 'Done'
if [[ -r /sys/kernel/security/lockdown ]] && ! grep -qF '[none]' /sys/kernel/security/lockdown; then
  echo 'WARNING: the DAC needs kernel lockdown off. Turn off Secure Boot in the BIOS.'
fi
echo 'Setup finished. Next, check the DAC voltages, then calibrate.'
