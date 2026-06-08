#!/usr/bin/env python3
"""
Example: Read and analyze MCAP recording data

This script demonstrates how to:
1. Open an MCAP file recorded by robotis_mcap_recorder
2. Extract trajectory, pose, and hand joint data
3. Perform basic analysis (speed, acceleration, task duration)
4. Export to other formats
"""

import json
from pathlib import Path
from typing import Dict, List, Tuple
import numpy as np
from datetime import datetime


def read_mcap_file(filepath: str) -> Dict[str, List[Tuple]]:
    """
    Read MCAP file and organize messages by topic.
    
    Returns:
        Dictionary mapping topic names to lists of (timestamp_ns, data_dict) tuples
    """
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
            
            # Parse JSON data
            try:
                data = json.loads(message.data.decode('utf-8'))
            except:
                data = message.data
            
            messages_by_topic[topic].append((message.log_time, data))
    
    return messages_by_topic


def analyze_hand_joints(messages: List[Tuple]) -> Dict:
    """Analyze hand joint trajectory."""
    if not messages:
        return {}
    
    times = np.array([msg[0] for msg in messages]) / 1e9  # Convert to seconds
    start_time = times[0]
    times = times - start_time  # Relative to start
    
    # Extract position data
    positions = []
    for _, data in messages:
        if 'position' in data:
            positions.append(data['position'])
    
    if not positions:
        return {'duration': times[-1], 'message_count': len(messages)}
    
    positions = np.array(positions)
    
    # Calculate statistics
    return {
        'duration': times[-1],
        'message_count': len(messages),
        'position_mean': np.mean(positions, axis=0).tolist(),
        'position_std': np.std(positions, axis=0).tolist(),
        'position_min': np.min(positions, axis=0).tolist(),
        'position_max': np.max(positions, axis=0).tolist(),
        'average_message_rate': len(messages) / times[-1],
    }


def analyze_poses(messages: List[Tuple]) -> Dict:
    """Analyze pose trajectory (position and orientation)."""
    if not messages:
        return {}
    
    times = np.array([msg[0] for msg in messages]) / 1e9
    start_time = times[0]
    times = times - start_time
    
    positions = []
    for _, data in messages:
        if 'position' in data:
            positions.append(data['position'])
    
    if not positions:
        return {'duration': times[-1], 'message_count': len(messages)}
    
    positions = np.array(positions)
    
    # Calculate velocity
    dt = np.diff(times)
    displacement = np.diff(positions, axis=0)
    velocity = displacement / dt[:, np.newaxis]
    speed = np.linalg.norm(velocity, axis=1)
    
    return {
        'duration': times[-1],
        'message_count': len(messages),
        'position_range': np.linalg.norm(positions[-1] - positions[0]),
        'average_speed': np.mean(speed),
        'max_speed': np.max(speed),
        'traveled_distance': np.sum(np.linalg.norm(displacement, axis=1)),
    }


def generate_report(mcap_file: str, output_file: Optional[str] = None):
    """Generate a summary report of the recording."""
    print(f"\n{'='*60}")
    print(f"MCAP Recording Analysis Report")
    print(f"{'='*60}")
    print(f"File: {mcap_file}")
    print(f"Size: {Path(mcap_file).stat().st_size / 1024 / 1024:.2f} MB")
    
    # Read MCAP file
    messages = read_mcap_file(mcap_file)
    
    if not messages:
        print("No messages found in MCAP file")
        return
    
    print(f"\nTopics recorded: {len(messages)}")
    print(f"{'-'*60}")
    
    report_data = {
        'file': mcap_file,
        'timestamp': datetime.now().isoformat(),
        'topics': {}
    }
    
    # Analyze each topic
    for topic, topic_messages in sorted(messages.items()):
        print(f"\n{topic}")
        
        if 'hand_joints' in topic:
            analysis = analyze_hand_joints(topic_messages)
            for key, value in analysis.items():
                if isinstance(value, list):
                    print(f"  {key}: {len(value)} joints")
                else:
                    print(f"  {key}: {value:.4f}")
        
        elif 'pose' in topic:
            analysis = analyze_poses(topic_messages)
            for key, value in analysis.items():
                print(f"  {key}: {value:.4f}" if isinstance(value, (int, float)) else f"  {key}: {value}")
        
        else:
            # Generic analysis
            print(f"  Messages: {len(topic_messages)}")
            if topic_messages:
                times = np.array([msg[0] for msg in topic_messages]) / 1e9
                duration = times[-1] - times[0]
                rate = len(topic_messages) / duration if duration > 0 else 0
                print(f"  Duration: {duration:.2f}s")
                print(f"  Rate: {rate:.1f} Hz")
        
        report_data['topics'][topic] = {
            'message_count': len(topic_messages),
            'analysis': analysis if 'analysis' in locals() else {}
        }
    
    # Save report
    if output_file:
        import json
        with open(output_file, 'w') as f:
            json.dump(report_data, f, indent=2)
        print(f"\nReport saved to: {output_file}")
    
    print(f"\n{'='*60}\n")


if __name__ == '__main__':
    import sys
    from typing import Optional
    
    if len(sys.argv) < 2:
        print("Usage: python3 analyze_mcap.py <mcap_file> [output_report.json]")
        print("\nExample:")
        print("  python3 analyze_mcap.py vuer_sh5_20240101_143022.mcap report.json")
        sys.exit(1)
    
    mcap_file = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    if not Path(mcap_file).exists():
        print(f"Error: File not found: {mcap_file}")
        sys.exit(1)
    
    generate_report(mcap_file, output_file)
