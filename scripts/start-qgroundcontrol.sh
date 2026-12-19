#!/bin/bash
# Opens QGroundControl. This one must run in a normal laptop window.
if [ -f /opt/ros/humble/setup.bash ]; then
  echo "This window is inside the container. Open a new terminal window and run this there."
  exit 1
fi
exec ~/Downloads/QGroundControl-x86_64.AppImage "$@"
