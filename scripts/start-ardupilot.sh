#!/bin/bash
# Starts ArduPilot for the simulated F450. Works from the laptop or the container.
#   start-ardupilot.sh        without GPS (optical flow)
#   start-ardupilot.sh gps    with GPS
# Your location is read from ~/ardu_ws/my-home.parm
if [ ! -f /opt/ros/humble/setup.bash ]; then
  exec distrobox enter ros-humble -- bash "$(realpath "$0")" "$@"
fi
source ~/ros-humble-env.sh
source ~/ardu_ws/install/setup.bash
cd ~/ardu_ws || exit 1

mine=~/ardu_ws/my-home.parm
params=install/ardupilot_sitl/share/ardupilot_sitl/config/default_params/copter.parm,$HOME/drone/params/f450.parm
if [ "$1" = gps ]; then
  shift
  echo "Flying with GPS"
else
  echo "Flying without GPS"
  params=$params,$HOME/drone/params/no-gps.parm
  [ -f "$mine" ] && params=$params,$mine
fi

home=()
if [ -f "$mine" ]; then
  value() { awk -v key="AHRS_ORIGIN_$1" '$1 == key { print $2 }' "$mine"; }
  home=(--home "$(value LAT),$(value LON),$(value ALT),90")
fi
exec arducopter --model JSON "${home[@]}" --serial0 udpclient:127.0.0.1:14550 --defaults "$params" "$@"
