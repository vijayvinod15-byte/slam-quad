# Run inside the ros-humble container with:  source ~/ros-humble-env.sh
# Clears the laptop's ROS 2 Lyrical settings, then loads ROS 2 Humble.
if [ ! -f /opt/ros/humble/setup.bash ]; then
  echo "You are on the laptop. First run: distrobox enter ros-humble"
else
  unset ROS_DISTRO ROS_VERSION ROS_PYTHON_VERSION AMENT_PREFIX_PATH AMENT_CURRENT_PREFIX \
    CMAKE_PREFIX_PATH COLCON_PREFIX_PATH PYTHONPATH LD_LIBRARY_PATH PKG_CONFIG_PATH \
    GZ_CONFIG_PATH GZ_SIM_RESOURCE_PATH GZ_SIM_SYSTEM_PLUGIN_PATH
  export PATH="$(echo "$PATH" | tr ':' '\n' | grep -v '^/opt/ros/' | paste -sd:)"
  case ":$PATH:" in *":$HOME/ardu_ws/Micro-XRCE-DDS-Gen/scripts:"*) ;;
    *) export PATH="$PATH:$HOME/ardu_ws/Micro-XRCE-DDS-Gen/scripts" ;;
  esac
  export GZ_VERSION=harmonic
  source /opt/ros/humble/setup.bash
  echo "Ready: ROS 2 $ROS_DISTRO, Gazebo $GZ_VERSION"
fi
