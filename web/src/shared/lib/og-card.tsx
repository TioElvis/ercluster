import { readFile } from "node:fs/promises";
import { join } from "node:path";

import { ImageResponse } from "next/og";

import { SITE_HOST, SITE_NAME } from "./site";

/** The preview card, drawn at build time over the pixel-art Colosseum. */
export async function ogCard(width: number, height: number): Promise<ImageResponse> {
  const art = await readFile(join(process.cwd(), "public", "rome-pixel.png"));
  return new ImageResponse(
    (
      <div style={{ display: "flex", width: "100%", height: "100%", background: "#1c1d17" }}>
        {/* eslint-disable-next-line @next/next/no-img-element -- rendered to a PNG */}
        <img
          src={`data:image/png;base64,${art.toString("base64")}`}
          alt=""
          width={width}
          height={height}
          style={{ position: "absolute", objectFit: "cover" }}
        />
        {/* Darkens the art behind the text. */}
        <div
          style={{
            position: "absolute",
            display: "flex",
            width: "100%",
            height: "100%",
            background: "linear-gradient(90deg, rgba(20,21,16,0.93), rgba(20,21,16,0.5))",
          }}
        />
        <div
          style={{
            position: "relative",
            display: "flex",
            flexDirection: "column",
            justifyContent: "center",
            padding: 68,
            color: "#e8ede9",
          }}
        >
          <div style={{ fontSize: 112 }}>{SITE_NAME}</div>
          <div style={{ fontSize: 40, marginTop: 40 }}>Siamo una community di Roma.</div>
          <div style={{ fontSize: 30, marginTop: 24, color: "#c3c8c1" }}>
            {"Codice, peer learning e 'na birra dopo er push."}
          </div>
          <div style={{ fontSize: 30, marginTop: 64, color: "#ff5a68" }}>{SITE_HOST}</div>
        </div>
      </div>
    ),
    { width, height },
  );
}
