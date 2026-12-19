#!/bin/bash
# Opens the test room with the drone in it. Works from any window.
if [ ! -f /opt/ros/humble/setup.bash ]; then
  exec distrobox enter ros-humble -- bash "$(realpath "$0")" "$@"
fi
source ~/ros-humble-env.sh
source ~/ardu_ws/install/setup.bash
export GZ_SIM_RESOURCE_PATH=~/drone/models:$GZ_SIM_RESOURCE_PATH
exec gz sim -r ~/drone/worlds/room.sdf "$@"
