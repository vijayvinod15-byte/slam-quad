#!/bin/bash
# Saves the map you see in RViz to ~/drone/maps. Works from any window.
if [ ! -f /opt/ros/humble/setup.bash ]; then
  exec distrobox enter ros-humble -- bash "$(realpath "$0")" "$@"
fi
source ~/ros-humble-env.sh
folder=~/drone/maps
name=${1:-room}
mkdir -p "$folder" && cd "$folder" || exit 1
if ros2 run nav2_map_server map_saver_cli -f "$name" --fmt png --ros-args -p use_sim_time:=true; then
  echo "Saved: $folder/$name.png"
else
  echo "Not saved. Is start-mapping.sh still running?"
  exit 1
fi
