import cv2
import numpy as np
import os

def generate_video(filename="tools/sample.mp4", num_frames=10, fps=10, width=1920, height=1080):
    print(f"Generating dummy video at {filename} with {num_frames} frames...")
    os.makedirs(os.path.dirname(filename), exist_ok=True)
    fourcc = cv2.VideoWriter_fourcc(*'mp4v')
    out = cv2.VideoWriter(filename, fourcc, fps, (width, height))

    for i in range(num_frames):
        # Create a mostly black frame
        frame = np.zeros((height, width, 3), dtype=np.uint8)
        # Add some text that changes per frame
        text = f"Frame: {i}"
        cv2.putText(frame, text, (100, 100), cv2.FONT_HERSHEY_SIMPLEX, 3, (255, 255, 255), 5)
        out.write(frame)

    out.release()
    print("Done generating.")

if __name__ == "__main__":
    generate_video()
