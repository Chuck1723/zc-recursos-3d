// Funciones nuevas que se insertan antes de prepModel() en "Magia · Alertas"
// ---- Slytherin: re-pintar oro -> plata y dorado brillante -> esmeralda (en la textura) ----
function silverize(root) {
  root.traverse((o) => {
    if (!o.isMesh || !o.material) return;
    (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => {
      const map = m.map; if (!map || !map.image || map.userData.sv) return;
      try {
        const img = map.image, w = Math.min(1024, img.width || 1024), h = Math.min(1024, img.height || 1024);
        const cv = document.createElement('canvas'); cv.width = w; cv.height = h;
        const cx = cv.getContext('2d', { willReadFrequently: true }); cx.drawImage(img, 0, 0, w, h);
        const id = cx.getImageData(0, 0, w, h), d = id.data;
        for (let i = 0; i < d.length; i += 4) {
          const r = d[i] / 255, g = d[i + 1] / 255, b = d[i + 2] / 255;
          const mx = Math.max(r, g, b), mn = Math.min(r, g, b), v = mx, s = mx ? (mx - mn) / mx : 0;
          if (s < 0.16 || v < 0.33) continue;
          let hh = 0; const dd = mx - mn;
          if (mx === r) hh = 60 * (((g - b) / dd) % 6); else if (mx === g) hh = 60 * ((b - r) / dd + 2); else hh = 60 * ((r - g) / dd + 4);
          if (hh < 0) hh += 360;
          if (hh < 18 || hh > 68) continue;
          if (v > 0.62 && s > 0.5 && hh > 38) {
            // dorado brillante (líquidos, brillos) -> esmeralda
            const H = 150 / 60, S = Math.min(1, s * 1.05), V = v * 0.92, C = V * S, X = C * (1 - Math.abs((H % 2) - 1)), M = V - C;
            const rgb = H < 1 ? [C, X, 0] : H < 2 ? [X, C, 0] : H < 3 ? [0, C, X] : [0, X, C];
            d[i] = (rgb[0] + M) * 255; d[i + 1] = (rgb[1] + M) * 255; d[i + 2] = (rgb[2] + M) * 255;
          } else {
            // oro -> plata antigua
            const l = 0.3 * r + 0.59 * g + 0.11 * b, t = Math.min(1, (s - 0.16) / 0.25);
            const sr = Math.min(1, l * 1.06), sg = Math.min(1, l * 1.1), sb = Math.min(1, l * 1.15);
            d[i] = (r + (sr - r) * t) * 255; d[i + 1] = (g + (sg - g) * t) * 255; d[i + 2] = (b + (sb - b) * t) * 255;
          }
        }
        cx.putImageData(id, 0, 0);
        const tx = new THREE.CanvasTexture(cv);
        tx.colorSpace = map.colorSpace; tx.flipY = map.flipY; tx.wrapS = map.wrapS; tx.wrapT = map.wrapT; tx.channel = map.channel; tx.anisotropy = 4;
        tx.userData.sv = true; m.map = tx; m.needsUpdate = true;
      } catch (e) { console.warn('MG silverize', e); }
    });
  });
}
// ---- Slytherin: la serpiente sale junto al marco en subs y raids ----
function attachSnake(cur, kind) {
  const T = cur.T || 10, magic = col(kind === 'raid' ? 'raidColor' : 'subColor', '#38ff8a'), silver = new THREE.Color(0xd6e2f0);
  const box = new THREE.Box3().setFromObject(A.snake), sz = new THREE.Vector3(), ctr = new THREE.Vector3(); box.getSize(sz); box.getCenter(ctr);
  const S = (FH * num('snakeSize', 0.95)) / Math.max(0.001, sz.y);
  const m = A.snake.clone(true); m.position.set(-ctr.x, -box.min.y, -ctr.z);
  const inner = new THREE.Group(); inner.add(m); const grp = new THREE.Group(); grp.add(inner); fxRoot.add(grp);
  const uni = { uT: { value: 0 }, uAmp: { value: 0 } };
  const y0 = (box.min.y + sz.y * 0.45).toFixed(4), y1 = box.max.y.toFixed(4), ax = (sz.x * 0.07).toFixed(4), az = (sz.z * 0.05).toFixed(4);
  m.traverse((o) => {
    if (!o.isMesh || !o.material) return;
    o.material = o.material.clone(); o.material.envMapIntensity = 0.9;
    o.material.onBeforeCompile = (sh) => {
      sh.uniforms.uT = uni.uT; sh.uniforms.uAmp = uni.uAmp;
      sh.vertexShader = 'uniform float uT; uniform float uAmp;\n' + sh.vertexShader.replace('#include <begin_vertex>',
        `#include <begin_vertex>\n float hw = smoothstep(${y0}, ${y1}, position.y);\n transformed.x += sin(uT*2.2 + position.y*4.0) * uAmp * hw * ${ax};\n transformed.z += cos(uT*1.7 + position.y*3.0) * uAmp * hw * ${az};`);
    };
    o.material.needsUpdate = true;
  });
  const eye = makeGlow(magic, 1.1); fxRoot.add(eye);
  const headLocal = new THREE.Vector3(ctr.x, box.max.y - sz.y * 0.1, ctr.z + sz.z * 0.15), hw = new THREE.Vector3();
  const side = fv('snakeSide', 'right') === 'left' ? -1 : 1;
  const half = sz.x * S * 0.55;
  const X = clamp(stage.position.x + side * (FW * 0.5 + half * 0.9), -VW / 2 + half, VW / 2 - half);
  const Yb = stage.position.y - FH * 0.5;
  let hissed = false;
  const up = cur.update;
  cur.update = (t, dt) => {
    up(t, dt);
    uni.uT.value = t;
    const rise = ease.out(seg(t, 0.25, 1.45)), out = ease.in(seg(t, T - 1.0, T - 0.15)), a = rise * (1 - out);
    grp.visible = a > 0.001; eye.visible = grp.visible;
    grp.position.set(X, Yb - (1 - a) * FH * 1.3, 0.6);
    grp.rotation.set(0, -side * 0.35 + (1 - rise) * Math.PI * 1.2 + Math.sin(t * 0.9) * 0.12, Math.sin(t * 1.3) * 0.05);
    inner.scale.setScalar(S * (0.6 + 0.4 * a) * (1 + Math.sin(t * 2.6) * 0.015));
    uni.uAmp.value = a;
    grp.updateMatrixWorld(true); m.localToWorld(hw.copy(headLocal));
    eye.position.copy(hw); eye.position.z += 0.2; eye.scale.setScalar(Math.max(0.001, a * (0.75 + 0.25 * Math.sin(t * 6))));
    if (!hissed && t > 1.6) { hissed = true; burst(hw, 90, 3.2, [magic, magic, silver], { size: 34, life: 1.6, g: 0.6, drag: 1.4, up: 0.8 }); }
  };
}
