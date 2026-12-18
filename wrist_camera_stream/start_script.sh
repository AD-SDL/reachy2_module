#!/bin/bash
cd /home/bedrock/workspace/reachy2_module/wrist_camera_stream
source .venv/bin/activate
python3 grpc_camera_publisher.py
