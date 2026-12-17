# Vidéo de lancement Birdy Agent (Remotion)

Vidéo verticale 1080x1920, 30 i/s, 59,5 s, avec une musique originale épique, libre de droits
(`musique.py` la génère dans `public/musique.mp3`, 120 BPM, calée sur les scènes).

```bash
cd tools/video
npm install
python3 musique.py
npx remotion render src/index.ts Lancement out/birdy-agent-video.mp4 --codec=h264 --crf=20
```

Puis version légère pour le site :

```bash
ffmpeg -i out/birdy-agent-video.mp4 -c:v libx264 -crf 23 -preset slow -pix_fmt yuv420p -c:a aac -b:a 128k -movflags +faststart ../../flyer/birdy-agent-video.mp4
```

Les textes sont dans `src/Scenes.tsx`, les durées dans `src/Video.tsx`.
