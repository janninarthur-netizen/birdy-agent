# Vidéo de lancement Birdy Agent (Remotion)

Vidéo verticale 1080x1920, 30 i/s, environ 59 s, sans musique.

```bash
cd tools/video
npm install
npx remotion render src/index.ts Lancement out/birdy-agent-video.mp4 --codec=h264 --crf=20
```

Puis compression pour WhatsApp (avec piste audio muette) :

```bash
ffmpeg -i out/birdy-agent-video.mp4 -f lavfi -i anullsrc=r=44100:cl=stereo -shortest -c:v libx264 -crf 23 -preset slow -pix_fmt yuv420p -c:a aac -b:a 64k -movflags +faststart ../../flyer/birdy-agent-video.mp4
```

Les textes sont dans `src/Scenes.tsx`, les durées dans `src/Video.tsx`.
