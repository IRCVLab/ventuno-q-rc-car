"""Record a short MIPI CSI test clip on an Arduino VENTUNO Q."""

import argparse
from pathlib import Path
import tempfile


CAMERA_GUIDE = "https://docs.arduino.cc/tutorials/ventuno-q/mipi-csi-camera/"


def record(camera, output):
    try:
        import gi

        gi.require_version("Gst", "1.0")
        from gi.repository import GLib, Gst
    except (ImportError, ValueError) as error:
        raise RuntimeError(
            "GStreamer Python bindings are missing (python3-gi and "
            "gir1.2-gstreamer-1.0). Run with the board's /usr/bin/python3."
        ) from error

    Gst.init(None)
    try:
        pipeline = Gst.parse_launch(
            f"qtiqmmfsrc camera={camera} name=camsrc video_0::type=preview ! "
            "video/x-raw,format=NV12_Q08C,width=640,height=480,framerate=30/1,"
            "interlace-mode=progressive,colorimetry=bt601 ! queue ! "
            "v4l2h264enc capture-io-mode=4 output-io-mode=5 ! "
            "h264parse ! video/x-h264,alignment=au ! "
            "identity name=frame_limit eos-after=91 ! mp4mux ! filesink name=video"
        )
    except GLib.Error as error:
        raise RuntimeError(f"Cannot build the camera pipeline: {error.message}") from error

    pipeline.get_by_name("video").set_property("location", str(output))
    try:
        pipeline.set_state(Gst.State.PLAYING)
        message = pipeline.get_bus().timed_pop_filtered(
            25 * Gst.SECOND, Gst.MessageType.ERROR | Gst.MessageType.EOS
        )
        if message is None:
            raise RuntimeError("Timed out waiting for a complete video clip.")
        if message.type == Gst.MessageType.ERROR:
            error, _ = message.parse_error()
            raise RuntimeError(error.message)
        stats = pipeline.get_by_name("frame_limit").get_property("stats")
        return stats.get_value("num-buffers")
    finally:
        pipeline.set_state(Gst.State.NULL)


def main():
    parser = argparse.ArgumentParser(
        description="Record an approximately 3-second CSI camera test clip.",
        epilog=f"Run in the VENTUNO Q Linux terminal. Camera setup: {CAMERA_GUIDE}",
    )
    parser.add_argument(
        "--camera", type=int, choices=range(3), default=0,
        help="camera index reported by GStreamer (default: 0)",
    )
    args = parser.parse_args()

    output = None
    saved = False
    try:
        with tempfile.NamedTemporaryFile(
            dir=Path.cwd(), prefix=f"csi-camera-{args.camera}-",
            suffix=".mp4", delete=False,
        ) as clip:
            output = Path(clip.name)
        frames = record(args.camera, output)
        if frames < 2 or not output.stat().st_size:
            raise RuntimeError("The pipeline returned no usable video.")
        saved = True
    except (OSError, RuntimeError) as error:
        parser.exit(
            1, f"Camera {args.camera} failed: {error}\n"
            f"Check the ribbon connection, sensor support, and camera packages. {CAMERA_GUIDE}\n",
        )
    except KeyboardInterrupt:
        parser.exit(130, "Camera check interrupted.\n")
    finally:
        if output is not None and not saved:
            output.unlink(missing_ok=True)

    print(f"Camera {args.camera} recorded video: {output}")


if __name__ == "__main__":
    main()
