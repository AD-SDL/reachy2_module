import argparse
import time
from concurrent import futures
import cv2
import grpc
import camera_pb2
import camera_pb2_grpc


class CameraServicer(camera_pb2_grpc.CameraServiceServicer):
    def __init__(self, camera_address):
        self.camera_address = camera_address

    def StreamFrames(self, request, context):
        device_idx = request.device_index
        quality = request.jpeg_quality if 1 <= request.jpeg_quality <= 100 else 80

        cap = cv2.VideoCapture(self.camera_address)
        if not cap.isOpened():
            context.abort(grpc.StatusCode.NOT_FOUND, f"Cannot open USB camera {self.camera_address}")

        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), quality]

        try:
            while context.is_active():
                ret, frame = cap.read()
                if not ret:
                    context.abort(grpc.StatusCode.INTERNAL, "Failed to read frame from camera")

                success, buffer = cv2.imencode(".jpg", frame, encode_param)
                if not success:
                    continue

                height, width = frame.shape[:2]
                yield camera_pb2.Frame(
                    image_data=buffer.tobytes(),
                    timestamp_ns=time.time_ns(),
                    width=width,
                    height=height,
                )
        finally:
            cap.release()


def serve(camera_address, port):
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=4))
    camera_pb2_grpc.add_CameraServiceServicer_to_server(CameraServicer(camera_address), server)
    server.add_insecure_port(f"[::]:{port}")
    server.start()
    print(f"USB Camera gRPC publisher for {camera_address} running on port {port}...")
    server.wait_for_termination()


def main():
    parser = argparse.ArgumentParser(description="USB camera gRPC publisher")
    parser.add_argument("--camera", default="/dev/wrist_cam_1",
                        help="Camera device address (default: %(default)s)")
    parser.add_argument("--port", default="50052",
                        help="Port to serve gRPC on (default: %(default)s)")
    args = parser.parse_args()
    serve(args.camera, args.port)


if __name__ == "__main__":
    main()
