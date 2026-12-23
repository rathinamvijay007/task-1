import { useEffect, useMemo, useState } from "react";
import Lanyard from "./Lanyard";

function printCard(s, side, photo?: HTMLImageElement) {
  const canvas = document.createElement("canvas");
  const strap = side === "strap";
  canvas.width = strap ? 900 : 768;
  canvas.height = strap ? 110 : 1080;
  const ctx = canvas.getContext("2d")!;
  const navy = "#102447",
    teal = "#50e1cb";
  function rect(x, y, w, h, color) {
    ctx.fillStyle = color;
    ctx.fillRect(x, y, w, h);
  }
  function text(
    value,
    y,
    size,
    color = navy,
    weight = 600,
    x = 384,
    width = 680,
  ) {
    ctx.fillStyle = color;
    ctx.font = weight + " " + size + "px Segoe UI, sans-serif";
    ctx.textAlign = "center";
    ctx.fillText(String(value || "Not Available"), x, y, width);
  }
  if (strap) {
    rect(0, 0, 900, 110, "#111111");
    for (const x of [225, 675]) {
      text("EduIntel", 78, 64, "white", 700, x, 340);
      rect(x + 195, 40, 25, 25, teal);
    }
  } else {
    rect(0, 0, 768, 1080, "#fff");
    rect(0, 0, 768, side === "front" ? 396 : 245, navy);
    text("EduIntel", 194, 78, "white", 700);
    if (side === "front") {
      ctx.save();
      ctx.beginPath();
      ctx.arc(384, 403, 164, 0, Math.PI * 2);
      ctx.clip();
      rect(220, 239, 328, 328, "#deebff");
      if (photo) {
        const d = Math.min(photo.naturalWidth, photo.naturalHeight);
        ctx.drawImage(
          photo,
          (photo.naturalWidth - d) / 2,
          (photo.naturalHeight - d) / 2,
          d,
          d,
          220,
          239,
          328,
          328,
        );
      } else
        text(
          s.name
            .trim()
            .split(/\s+/)
            .slice(0, 2)
            .map((a) => a[0])
            .join("")
            .toUpperCase(),
          449,
          132,
          "#2656c4",
          700,
        );
      ctx.restore();
      ctx.strokeStyle = "white";
      ctx.lineWidth = 16;
      ctx.stroke();
      text(s.name, 680, 65, navy, 700);
      text(s.reg, 759, 48, "#2456c9");
      text("Section " + s.section + "   /   Semester " + s.semester, 876, 39);
    } else {
      [
        ["DEPARTMENT", s.bio.department],
        ["PROGRAMME", s.bio.programme],
        ["YEAR", s.bio.year],
        ["REGISTER NUMBER", s.reg],
      ].forEach(([label, value], i) => {
        text(label, 332 + i * 166, 30, "#537299");
        text(value, 396 + i * 166, 45);
      });
    }
    rect(0, 950, 768, 130, navy);
    text("S T U D E N T   I D", 1032, 40, teal, 700);
  }
  return canvas.toDataURL();
}
export default function StudentBadge({ s, photo }) {
  const [image, setImage] = useState<HTMLImageElement>();
  useEffect(() => {
    if (!photo) return;
    const img = new Image();
    img.crossOrigin = "anonymous";
    img.onload = () => setImage(img);
    img.src = photo;
    return () => {
      img.onload = null;
    };
  }, [photo]);
  const front = useMemo(() => printCard(s, "front", image), [s, image]);
  const back = useMemo(() => printCard(s, "back"), [s]);
  const band = useMemo(() => printCard(null, "strap"), []);
  return (
    <div className="badgeStage" aria-label="Student ID card">
      <img alt="" src={front} className="flatBadge" />
      <Lanyard
        className="lanyard"
        frontImage={front}
        backImage={back}
        strapImage={band}
        imageFit="cover"
        cardColor="#ffffff"
        orientation="portrait"
        finish="glossy"
        cornerRadius={0.3}
        size={0.6}
        anchor="center"
        strapLength={0.5}
        strapColor="#111111"
        strapWidth={0.65}
        metal="silver"
        gravity={1}
        damping={0.5}
        elasticity={0.5}
        breeze={0.5}
        interactive
        intro
      />
      <small>Drag to swing · Click to flip</small>
    </div>
  );
}
