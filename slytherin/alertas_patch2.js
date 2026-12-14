// ---- Slytherin: llamas vivas sobre las velas pintadas del marco ----
let CFX = null;
function candleFX(t, a) {
  if (fv('frameCandles', 'yes') === 'no') return;
  if (!CFX) {
    const c = col('candleColor', '#5dff9e'), core = new THREE.Color(0xeafff2);
    CFX = [0, 1].map(() => { const halo = makeGlow(c, 1), mid = makeGlow(c, 1), hot = makeGlow(core, 1); stage.add(halo, mid, hot); return { halo, mid, hot }; });
  }
  const pos = [[num('candleLX', 0.0905), num('candleY', 0.085)], [num('candleRX', 0.9096), num('candleY', 0.085)]];
  CFX.forEach((f, i) => {
    const n = Math.sin(t * 9.3 + i * 4) * 0.5 + Math.sin(t * 15.7 + i) * 0.3 + Math.sin(t * 3.1 + i * 2) * 0.2;
    const fl = 1 + 0.16 * n, k = Math.max(0.001, a);
    const x = (pos[i][0] - 0.5) * FW + Math.sin(t * 2.4 + i * 3) * FH * 0.006, y = (0.5 - pos[i][1]) * FH;
    f.halo.position.set(x, y, 0.06); f.halo.scale.setScalar(FH * 0.62 * fl * k);
    f.mid.position.set(x, y + FH * 0.008, 0.07); f.mid.scale.setScalar(FH * 0.16 * fl * k);
    f.hot.position.set(x, y + FH * 0.012, 0.08); f.hot.scale.set(FH * 0.035 * k, FH * 0.07 * fl * k, 1);
    f.halo.visible = f.mid.visible = f.hot.visible = a > 0.001;
  });
}
