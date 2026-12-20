import os, subprocess, glob, cv2

chunk_sec = int(os.environ.get("CHUNK_SEC", "15"))
input_file = "input.mp4"

os.makedirs("chunks", exist_ok=True)
os.makedirs("styled_chunks", exist_ok=True)

subprocess.run([
    "ffmpeg", "-y", "-i", input_file,
    "-c", "copy", "-map", "0", "-segment_time", str(chunk_sec),
    "-f", "segment", "chunks/part_%03d.mp4"
], check=True)

parts = sorted(glob.glob("chunks/part_*.mp4"))

for i, part in enumerate(parts):
    cap = cv2.VideoCapture(part)
    fps = cap.get(cv2.CAP_PROP_FPS) or 24
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if w > 720:
        h = int(h * (720 / w))
        w = 720

    raw_out = f"styled_chunks/raw_{i:03d}.mp4"
    writer = cv2.VideoWriter(raw_out, cv2.VideoWriter_fourcc(*"mp4v"), fps, (w, h))

    while True:
        ok, frame = cap.read()
        if not ok:
            break
        frame = cv2.resize(frame, (w, h))
        smooth = cv2.bilateralFilter(frame, 7, 60, 60)
        gray = cv2.medianBlur(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), 5)
        edges = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY, 9, 7)
        out_frame = cv2.bitwise_and(smooth, cv2.cvtColor(edges, cv2.COLOR_GRAY2BGR))
        writer.write(out_frame)

    cap.release()
    writer.release()

    final_part = f"styled_chunks/part_{i:03d}.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-i", raw_out, "-i", part,
        "-map", "0:v:0", "-map", "1:a?", "-c:v", "libx264", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-shortest", final_part
    ], check=True)

styled_parts = sorted(glob.glob("styled_chunks/part_*.mp4"))
with open("concat.txt", "w") as f:
    for p in styled_parts:
        f.write(f"file '{os.path.abspath(p)}'\n")

subprocess.run([
    "ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "concat.txt",
    "-c", "copy", "final_output.mp4"
], check=True)
