from pathlib import Path
import argparse
import cv2
import torch
from ultralytics import YOLO


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--source", default="footage/game_clip.mp4"
    )
    parser.add_argument(
        "--weights",
        default="runs/detect/disc5d/weights/best.pt"
    )
    parser.add_argument("--conf", type=float, default=0.30)
    parser.add_argument("--imgsz", type=int, default=640)
    parser.add_argument(
        "--output", default="runs/predict/demo.mp4"
    )
    args = parser.parse_args()

    device = 0 if torch.cuda.is_available() else "cpu"
    print("Using device:", device)

    model = YOLO(args.weights)

    cap = cv2.VideoCapture(args.source)

    if not cap.isOpened():
        raise RuntimeError("Could not open input video")

    fps = cap.get(cv2.CAP_PROP_FPS)
    if fps <= 0:
        raise RuntimeError("Invalid video frame rate")

    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))

    Path(args.output).parent.mkdir(
        parents=True, exist_ok=True
    )

    writer = cv2.VideoWriter(
        args.output,
        cv2.VideoWriter_fourcc(*"mp4v"),
        fps,
        (width, height)
    )

    if not writer.isOpened():
        cap.release()
        raise RuntimeError("Could not create output video")

    frame_number = 0

    try:
        while True:
            success, frame = cap.read()

            if not success:
                break

            result = model.predict(
                frame,
                imgsz=args.imgsz,
                conf=args.conf,
                device=device,
                verbose=False
            )[0]

            boxes = result.boxes.xyxy.cpu().numpy()
            scores = result.boxes.conf.cpu().numpy()

            # Draw all disc candidates
            for box, confidence in zip(boxes, scores):

                x1, y1, x2, y2 = map(int, box)

                cx = (x1 + x2) // 2
                cy = (y1 + y2) // 2

                color = (0, 255, 0)

                # Bounding box
                cv2.rectangle(
                    frame, (x1, y1), (x2, y2),
                    color, 2
                )

                # Highlight disc location
                radius = max(
                    15, (x2 - x1) // 2 + 8
                )

                cv2.circle(
                    frame, (cx, cy), radius, color, 2
                )

                # Confidence label
                cv2.putText(
                    frame,
                    f"Disc {confidence:.0%}",
                    (x1, max(20, y1 - 10)),
                    cv2.FONT_HERSHEY_SIMPLEX,
                    0.6, color, 2
                )

            # Status panel
            cv2.rectangle(
                frame, (10, 10), (350, 115),
                (25, 25, 25), -1
            )

            status = (
                "CANDIDATE DETECTED"
                if len(boxes) > 0
                else "SEARCHING"
            )

            cv2.putText(
                frame, "DISC TRACKER",
                (20, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7, (255, 255, 255), 2
            )

            cv2.putText(
                frame, status,
                (20, 65),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6, (255, 255, 255), 1
            )

            cv2.putText(
                frame,
                f"Candidates: {len(boxes)}",
                (20, 95),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6, (255, 255, 255), 1
            )

            writer.write(frame)

            frame_number += 1

            if frame_number % 30 == 0:
                print(
                    f"Processed {frame_number}/{total} frames"
                )

    finally:
        cap.release()
        writer.release()

    print("Video saved to:", args.output)


if __name__ == "__main__":
    main()