from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node
from pathlib import Path


def generate_launch_description():
    """
    Standalone launch file for MCAP recording nodes only.
    
    Usage:
        ros2 launch robotis_mcap_recorder recorder_only.launch.py model:=sh5
        ros2 launch robotis_mcap_recorder recorder_only.launch.py model:=sg2 auto_start:=true
    """
    
    # Declare arguments
    robot_model_arg = DeclareLaunchArgument(
        'model',
        default_value='sh5',
        description='Robot model: sh5 (humanoid), sg2 (gripper/arm), hx5 (hand-only)'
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
    
    camera_type_arg = DeclareLaunchArgument(
        'camera_type',
        default_value='stereo',
        description='Camera recording type: stereo, left_only, right_only'
    )
    
    codec_arg = DeclareLaunchArgument(
        'codec',
        default_value='h264',
        description='Video codec: h264, h265, mjpeg, png'
    )
    
    passthrough_arg = DeclareLaunchArgument(
        'passthrough_mode',
        default_value='true',
        description='Enable passthrough/mixed reality mode (see real world while controlling)'
    )
    
    # Create launch description
    ld = LaunchDescription([
        robot_model_arg,
        output_dir_arg,
        auto_start_arg,
        camera_type_arg,
        codec_arg,
        passthrough_arg,
    ])
    
    # VR MCAP Recorder Node
    vr_recorder_node = Node(
        package='robotis_mcap_recorder',
        executable='vr_mcap_recorder',
        name='vr_mcap_recorder',
        output='screen',
        parameters=[
            {'output_dir': LaunchConfiguration('output_dir')},
            {'robot_model': LaunchConfiguration('model')},
            {'auto_start': LaunchConfiguration('auto_start')},
            {'buffer_size': 1000},
        ]
    )
    ld.add_action(vr_recorder_node)
    
    # VR Headset Camera Recorder Node
    camera_recorder_node = Node(
        package='robotis_mcap_recorder',
        executable='vr_headset_camera_recorder',
        name='vr_headset_camera_recorder',
        output='screen',
        parameters=[
            {'output_dir': LaunchConfiguration('output_dir')},
            {'camera_type': LaunchConfiguration('camera_type')},
            {'codec': LaunchConfiguration('codec')},
            {'fps': 30},
            {'auto_start': LaunchConfiguration('auto_start')},
            # Passthrough/Mixed Reality parameters
            {'passthrough_mode': LaunchConfiguration('passthrough_mode')},
            {'passthrough_opacity': 1.0},  # 1.0 = full passthrough visibility
            {'record_passthrough': True},  # Record the passthrough video
            {'enable_spatial_awareness': True},  # Include spatial reference
        ]
    )
    ld.add_action(camera_recorder_node)
    
    return ld
