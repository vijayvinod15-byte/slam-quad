#!/bin/bash
# Flies the drone with the keyboard and stops before obstacles. Works from any window.
if [ ! -f /opt/ros/humble/setup.bash ]; then
  exec distrobox enter ros-humble -- bash "$(realpath "$0")" "$@"
fi
source ~/ros-humble-env.sh
source ~/ardu_ws/install/setup.bash
exec python3 ~/drone/mapping/fly_keyboard.py
