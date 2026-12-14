import streamlit as st
import subprocess, sys, os, re
import imageio_ffmpeg

ffmpeg_path = imageio_ffmpeg.get_ffmpeg_exe()

st.set_page_config(page_title="Smart Clipper", page_icon="✂️")
st.title("✂️ Smart Clipper - Web App")
st.write("YouTube link dalo, Interesting Clips + CC ke sath pao!")

url = st.text_input("YouTube Link Paste Karo:")
clip_len = st.selectbox("Har Clip Kitne Second Ka Ho?", [30, 45, 60])

if st.button("🔥 Clips Banao"):
    if not url:
        st.error("Pehle Link Dalo!")
    else:
        with st.spinner("Video Download Ho Rahi Hai..."):
            subprocess.run([sys.executable, "-m", "yt_dlp", "-f", "bv[height<=1080]+ba/b[height<=1080]", "--ffmpeg-location", ffmpeg_path, "--merge-output-format", "mp4", "-o", "video.mp4", url])
        st.success("Video Download Ho Gayi!")

        probe = subprocess.run([ffmpeg_path, "-i", "video.mp4"], capture_output=True, text=True)
        m = re.search(r"Duration: (\d+):(\d+):(\d+)", probe.stderr)
        total = int(m.group(1))*3600 + int(m.group(2))*60 + int(m.group(3))

        volumes = []
        for s in range(0, total-clip_len, 5):
            cmd = [ffmpeg_path, "-ss", str(s), "-i", "video.mp4", "-t", "5", "-af", "volumedetect", "-vn", "-sn", "-dn", "-f", "null", "-"]
            r = subprocess.run(cmd, capture_output=True, text=True)
            vm = re.search(r"mean_volume: ([\-\d\.]+)", r.stderr)
            vol = float(vm.group(1)) if vm else -99
            volumes.append((s, vol))
        volumes.sort(key=lambda x: x[1], reverse=True)
        picked = []
        for s, v in volumes:
            if all(abs(s-p) > 50 for p in picked):
                picked.append(s)
            if len(picked) == 3:
                break
        picked.sort()
        st.info(f"Interesting Parts: {picked}")

        has_subs = False
        with st.spinner("Subtitles (CC) Ban Rahe Hain..."):
            try:
                import whisper
                model = whisper.load_model("tiny")
                result = model.transcribe("video.mp4")
                with open("subs.srt", "w", encoding="utf-8") as f:
                    for i, seg in enumerate(result["segments"]):
                        start = seg["start"]; end = seg["end"]; text = seg["text"].strip()
                        def fmt(t):
                            h=int(t//3600); mm=int((t%3600)//60); s=int(t%60); ms=int((t%1)*1000)
                            return f"{h:02}:{mm:02}:{s:02},{ms:03}"
                        f.write(f"{i+1}\n{fmt(start)} --> {fmt(end)}\n{text}\n\n")
                has_subs = True
            except:
                st.warning("Subtitles nahi ban sake")

        for i, start in enumerate(picked):
            output = f"smart_clip_{i+1}.mp4"
            with st.spinner(f"Clip {i+1} Ban Raha Hai..."):
                vf = "crop=ih*9/16:ih,scale=1080:1920"
                if has_subs:
                    subs_path = os.path.abspath("subs.srt").replace("\\", "/").replace(":", "\\:")
                    vf += f",subtitles='{subs_path}':force_style='FontSize=22,PrimaryColour=&HFFFFFF&,Outline=2,Alignment=2,MarginV=120'"
                cmd = [ffmpeg_path, "-y", "-ss", str(start), "-i", "video.mp4", "-t", str(clip_len), "-vf", vf, "-c:v", "libx264", "-c:a", "aac", output]
                subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            st.video(output)
            with open(output, "rb") as f:
                st.download_button(f"⬇️ Clip {i+1} Download Karo", f, file_name=output, mime="video/mp4")
        st.success("HO GAYA!")