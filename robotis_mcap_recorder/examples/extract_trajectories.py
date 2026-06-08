#!/usr/bin/env python3
"""
Example: Extract and visualize trajectory data from MCAP

This script demonstrates how to:
1. Extract pose trajectories from MCAP
2. Plot arm motion paths
3. Analyze hand joint movements
4. Export data for analysis
"""

import json
from pathlib import Path
from typing import Dict, List, Tuple
import numpy as np

try:
    import matplotlib.pyplot as plt
    from mpl_toolkits.mplot3d import Axes3D
    MATPLOTLIB_AVAILABLE = True
except ImportError:
    MATPLOTLIB_AVAILABLE = False
    print("Warning: matplotlib not found. Install with: pip install matplotlib")


def read_mcap_file(filepath: str) -> Dict[str, List[Tuple]]:
    """Read MCAP file and return messages by topic."""
    try:
        from mcap.reader import Reader
    except ImportError:
        print("Error: mcap package not found. Install with: pip install mcap")
        return {}
    
    messages_by_topic = {}
    
    with open(filepath, 'rb') as f:
        reader = Reader(f)
        
        for schema, channel, message_index, message in reader.iter_messages():
            topic = channel.topic
            
            if topic not in messages_by_topic:
                messages_by_topic[topic] = []
            
            try:
                data = json.loads(message.data.decode('utf-8'))
            except:
                data = message.data
            
            messages_by_topic[topic].append((message.log_time, data))
    
    return messages_by_topic


def extract_trajectory(messages: List[Tuple]) -> np.ndarray:
    """Extract position trajectory from messages."""
    positions = []
    
    for _, data in messages:
        if 'position' in data and isinstance(data['position'], list):
            positions.append(data['position'])
    
    return np.array(positions) if positions else np.array([])


def plot_3d_trajectory(mcap_file: str, output_file: str = None):
    """Plot 3D trajectories of both arms."""
    if not MATPLOTLIB_AVAILABLE:
        print("Matplotlib not available. Install with: pip install matplotlib")
        return
    
    print(f"Reading MCAP file: {mcap_file}")
    messages = read_mcap_file(mcap_file)
    
    # Create figure
    fig = plt.figure(figsize=(12, 5))
    
    # Plot left wrist
    ax1 = fig.add_subplot(121, projection='3d')
    left_traj = extract_trajectory(messages.get('/vuer/sh5/pose_l_wrist', []))
    
    if len(left_traj) > 0:
        ax1.plot(left_traj[:, 0], left_traj[:, 1], left_traj[:, 2], 'b-', linewidth=2)
        ax1.scatter(*left_traj[0], color='g', s=100, label='Start')
        ax1.scatter(*left_traj[-1], color='r', s=100, label='End')
        ax1.set_xlabel('X (m)')
        ax1.set_ylabel('Y (m)')
        ax1.set_zlabel('Z (m)')
        ax1.set_title('Left Wrist Trajectory')
        ax1.legend()
    
    # Plot right wrist
    ax2 = fig.add_subplot(122, projection='3d')
    right_traj = extract_trajectory(messages.get('/vuer/sh5/pose_r_wrist', []))
    
    if len(right_traj) > 0:
        ax2.plot(right_traj[:, 0], right_traj[:, 1], right_traj[:, 2], 'r-', linewidth=2)
        ax2.scatter(*right_traj[0], color='g', s=100, label='Start')
        ax2.scatter(*right_traj[-1], color='r', s=100, label='End')
        ax2.set_xlabel('X (m)')
        ax2.set_ylabel('Y (m)')
        ax2.set_zlabel('Z (m)')
        ax2.set_title('Right Wrist Trajectory')
        ax2.legend()
    
    plt.tight_layout()
    
    if output_file:
        plt.savefig(output_file, dpi=150)
        print(f"Plot saved to: {output_file}")
    
    plt.show()


def export_to_csv(mcap_file: str, output_dir: str = None):
    """Export trajectory data to CSV files for analysis."""
    if not output_dir:
        output_dir = Path(mcap_file).parent / 'exported'
    
    output_dir = Path(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"Reading MCAP file: {mcap_file}")
    messages = read_mcap_file(mcap_file)
    
    # Export each topic to CSV
    for topic, topic_messages in messages.items():
        if not topic_messages:
            continue
        
        # Skip non-pose/joint topics for now
        if 'pose' not in topic and 'hand_joints' not in topic:
            continue
        
        # Extract data
        times = []
        data_list = []
        
        for timestamp, data in topic_messages:
            times.append(timestamp / 1e9)  # Convert to seconds
            data_list.append(data)
        
        if not data_list:
            continue
        
        # Create CSV filename
        topic_clean = topic.replace('/', '_').strip('_')
        csv_file = output_dir / f'{topic_clean}.csv'
        
        # Write CSV
        try:
            with open(csv_file, 'w') as f:
                # Write header
                if 'position' in data_list[0]:
                    f.write('time,x,y,z')
                    if 'orientation' in data_list[0]:
                        f.write(',qx,qy,qz,qw')
                    f.write('\n')
                    
                    # Write data
                    for t, data in zip(times, data_list):
                        pos = data.get('position', [0, 0, 0])
                        f.write(f'{t},{pos[0]},{pos[1]},{pos[2]}')
                        
                        if 'orientation' in data:
                            quat = data['orientation']
                            f.write(f',{quat[0]},{quat[1]},{quat[2]},{quat[3]}'  )
                        
                        f.write('\n')
                
                elif 'position' in data_list[0] and isinstance(data_list[0]['position'], list):
                    # Hand joints or similar
                    pos_len = len(data_list[0]['position'])
                    header = 'time,' + ','.join([f'joint_{i}' for i in range(pos_len)])
                    f.write(header + '\n')
                    
                    for t, data in zip(times, data_list):
                        f.write(f'{t},' + ','.join(map(str, data['position'])) + '\n')
            
            print(f"  Exported: {csv_file}")
        
        except Exception as e:
            print(f"  Error exporting {csv_file}: {e}")


if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 2:
        print("Usage: python3 extract_trajectories.py <mcap_file> [--plot] [--csv]")
        print("\nExamples:")
        print("  python3 extract_trajectories.py vuer_sh5_20240101_143022.mcap --plot")
        print("  python3 extract_trajectories.py vuer_sh5_20240101_143022.mcap --csv")
        sys.exit(1)
    
    mcap_file = sys.argv[1]
    
    if not Path(mcap_file).exists():
        print(f"Error: File not found: {mcap_file}")
        sys.exit(1)
    
    # Parse arguments
    plot = '--plot' in sys.argv
    csv = '--csv' in sys.argv
    
    if plot:
        plot_3d_trajectory(mcap_file, 
                          output_file=str(Path(mcap_file).parent / 'trajectory.png'))
    
    if csv:
        export_to_csv(mcap_file)
    
    if not plot and not csv:
        print("Please specify --plot and/or --csv")
