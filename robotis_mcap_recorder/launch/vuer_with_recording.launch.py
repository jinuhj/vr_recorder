from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from launch.launch_description_sources import PythonLaunchDescriptionSource
from pathlib import Path
import os


def generate_launch_description():
    """
    Launch file for recording ROBOTIS Vuer VR teleoperation with dual-arm trajectory data in MCAP format.
    
    Usage:
        ros2 launch robotis_mcap_recorder vuer_with_recording.launch.py model:=sh5
        ros2 launch robotis_mcap_recorder vuer_with_recording.launch.py model:=sg2 robot_model:=sg2
    """
    
    # Declare arguments
    model_arg = DeclareLaunchArgument(
        'model',
        default_value='sh5',
        description='Robot model: sh5 (humanoid), sg2 (gripper/arm), hx5 (hand-only)'
    )
    
    robot_model_arg = DeclareLaunchArgument(
        'robot_model',
        default_value='sh5',
        description='Robot model for MCAP recorder'
    )
    
    output_dir_arg = DeclareLaunchArgument(
        'output_dir',
        default_value=str(Path.home() / 'vuer_recordings'),
        description='Output directory for MCAP and video files'
    )
    
    auto_start_arg = DeclareLaunchArgument(
        'auto_start',
        default_value='false',
        description='Automatically start recording on launch'
    )
    
    record_camera_arg = DeclareLaunchArgument(
        'record_camera',
        default_value='true',
        description='Record headset camera feeds'
    )
    
    # Get the Vuer launch directory (assuming robotis_vuer is in the same ROS 2 workspace)
    vuer_launch_dir = os.path.join(
        Path(__file__).parent.parent.parent,
        'robotis_vuer', 'launch'
    )
    
    # Create launch description
    ld = LaunchDescription([
        model_arg,
        robot_model_arg,
        output_dir_arg,
        auto_start_arg,
        record_camera_arg,
    ])
    
    # Include Vuer launch file
    if os.path.exists(vuer_launch_dir):
        ld.add_action(
            IncludeLaunchDescription(
                PythonLaunchDescriptionSource(
                    os.path.join(vuer_launch_dir, 'vr.launch.py')
                ),
                launch_arguments={
                    'model': LaunchConfiguration('model'),
                }.items()
            )
        )
    
    # VR MCAP Recorder Node
    vr_recorder_node = Node(
        package='robotis_mcap_recorder',
        executable='vr_mcap_recorder',
        name='vr_mcap_recorder',
        output='screen',
        parameters=[
            {'output_dir': LaunchConfiguration('output_dir')},
            {'robot_model': LaunchConfiguration('robot_model')},
            {'auto_start': LaunchConfiguration('auto_start')},
            {'buffer_size': 1000},
        ]
    )
    ld.add_action(vr_recorder_node)
    
    # VR Headset Camera Recorder Node (optional)
    camera_recorder_node = Node(
        package='robotis_mcap_recorder',
        executable='vr_headset_camera_recorder',
        name='vr_headset_camera_recorder',
        output='screen',
        parameters=[
            {'output_dir': LaunchConfiguration('output_dir')},
            {'camera_type': 'stereo'},
            {'codec': 'h264'},
            {'fps': 30},
            {'auto_start': LaunchConfiguration('auto_start')},
        ],
        condition=IfNotCondition(Equals(LaunchConfiguration('record_camera'), 'false'))
    )
    ld.add_action(camera_recorder_node)
    
    return ld
