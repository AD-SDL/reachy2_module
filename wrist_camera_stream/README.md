# grpc_camera_publisher

A small gRPC server that captures frames from a USB camera with OpenCV and streams them to clients as JPEG images.

## Installation

Requires Python 3.10+.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

To regenerate the gRPC code, also install the dev tools: `pip install -e ".[dev]"`.

## Running the publisher

```bash
grpc-camera-publisher --camera /dev/wrist_cam_1 --port 50052
# or
python grpc_camera_publisher.py --camera /dev/wrist_cam_1 --port 50052
```

| Option     | Default            | Description                                  |
|------------|--------------------|----------------------------------------------|
| `--camera` | `/dev/wrist_cam_1` | Camera device path (anything `cv2.VideoCapture` accepts) |
| `--port`   | `50052`            | Port the gRPC server listens on (all interfaces) |

`start_script.sh` is an example launcher that activates the venv and starts the publisher.

## Running on boot

[example_local_config/](example_local_config/) has a udev rule and a systemd unit. Together they give the camera a stable device name and start the publisher on boot.

### udev rule (stable `/dev/wrist_cam_1` name)

[99-camera.rules](example_local_config/99-camera.rules) matches the wrist camera by USB vendor/product ID (`0c45:6366`). It makes the device readable and writable by all users and creates the symlink `/dev/wrist_cam_1`, which is the publisher's default `--camera`.

If your camera has a different ID, find it with `lsusb` and edit `idVendor`/`idProduct` in the rule first.

Install the rule and reload udev:

```bash
sudo cp example_local_config/99-camera.rules /etc/udev/rules.d/
sudo udevadm control --reload-rules
sudo udevadm trigger
```

Unplug the camera and plug it back in (or reboot), then check that the symlink exists:

```bash
ls -l /dev/wrist_cam_1
```

### systemd service

[wrist_camera_publisher.service](example_local_config/wrist_camera_publisher.service) runs `start_script.sh` at boot and restarts it if it fails.

1. Edit the paths for your machine. Both the service file and `start_script.sh` assume the repo is at `/home/bedrock/workspace/reachy2_module`. Update:
   - `WorkingDirectory` and `ExecStart` in `wrist_camera_publisher.service`
   - the `cd` path in `start_script.sh`

   The unit has no `User=` line, so it runs as root. Add `User=<your-user>` under `[Service]` if you want it to run as a regular user.
2. Create a virtual environment within `reachy2_module/wrist_camera_stream` and install appropriate dependencies:

   ```bash
   cd wrist_camera_stream
   python -m venv .venv
   source .venv/bin/activate
   pip install .
   ```

3. Make sure the start script is executable:

   ```bash
   chmod +x start_script.sh
   ```

4. Install, enable, and start the service:

   ```bash
   sudo cp example_local_config/wrist_camera_publisher.service /etc/systemd/system/
   sudo systemctl daemon-reload
   sudo systemctl enable --now wrist_camera_publisher.service
   ```

5. Check that it is running and view the logs:

   ```bash
   systemctl status wrist_camera_publisher.service
   journalctl -u wrist_camera_publisher.service -f
   ```

After you edit the unit file, run `sudo cp` and `sudo systemctl daemon-reload` again, then `sudo systemctl restart wrist_camera_publisher.service`. To stop it from starting on boot, run `sudo systemctl disable --now wrist_camera_publisher.service`.

## Viewing the stream

`demo_client.py` connects to a publisher, decodes the frames, and shows them in an OpenCV window. Press `q` to quit. Use `--server` to choose the publisher (default `reachy2.cels.anl.gov:50052`).

```bash
python demo_client.py --server <host>:50052
```

## API

Defined in [camera.proto](camera.proto):

- `CameraService.StreamFrames(StreamRequest) -> stream Frame`. This is a server-streaming RPC.
- `StreamRequest.jpeg_quality` is 1–100; anything out of range falls back to 80.
- `StreamRequest.device_index` is currently ignored. The server always opens the device given by `--camera`.
- `Frame` contains `image_data` (JPEG bytes), `timestamp_ns`, `width`, and `height`.

Each client stream opens the camera on its own, so two clients at once may fail if the device can't be shared.

## Regenerating the gRPC code

After editing `camera.proto`:

```bash
python -m grpc_tools.protoc -I. --python_out=. --grpc_python_out=. camera.proto
```
