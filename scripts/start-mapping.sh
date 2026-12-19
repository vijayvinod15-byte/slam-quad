#!/bin/bash
# Starts the map maker and RViz. Start Gazebo and ArduPilot first. Works from any window.
if [ ! -f /opt/ros/humble/setup.bash ]; then
  exec distrobox enter ros-humble -- bash "$(realpath "$0")" "$@"
fi
source ~/ros-humble-env.sh
source ~/ardu_ws/install/setup.bash
# Stop an old one that was left running, so there are never two map makers
old=drone/mapping/mapping.launch.py
if pkill -INT -f "$old"; then
  echo "Stopping the old map maker first"
  for i in {1..40}; do pgrep -f "$old" >/dev/null || break; sleep 0.25; done
  pkill -f "$old"
fi
exec ros2 launch ~/drone/mapping/mapping.launch.py "$@"
