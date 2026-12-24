// Cinematic dusk forest theme with flying birds, shared by all pages.
(() => {
  const calm = !!document.getElementById("task"); // study page: no motion, so participants are not distracted
  const css = `:root{--bg:#0f2027;--card:#172f36;--fg:#f1eadc;--ink:#f1eadc;--mute:#a9bdb6;--line:#31505a;--a:#f2b877;--blue:#e9a866;color-scheme:dark}
  html{overflow-x:clip;background:#0f2027}
  body{background:linear-gradient(#0f2027,#132a2c 50%,#0f2027);color:var(--fg);font-family:'Source Sans 3',system-ui,sans-serif;padding-top:0}
  h1,h2,h3,.stats b{font-family:'Cormorant Garamond',Georgia,serif;letter-spacing:.01em}h2{font-size:1.9rem;margin:2.2rem 0 .6rem}
  a{color:var(--a)}.leaflet-container a{color:#14607a}
  button,.btn{background:var(--a);color:#1b1a14;border:0;border-radius:2rem;padding:.5rem 1.1rem;cursor:pointer;text-decoration:none;display:inline-block;transition:filter .2s}
  button:hover,.btn:hover{filter:brightness(1.12)}
  select,input{background:var(--card);color:var(--fg);border:1px solid var(--line);border-radius:.6rem}
  :focus-visible{outline:2px solid #ffe0a8;outline-offset:2px}
  section,aside,#prof,.scroll{background:var(--card);border:1px solid var(--line);border-radius:1rem;padding:.9rem 1.1rem}
  section{margin-top:1.2rem}section .scroll{border:0;padding:0}header{border:0}
  #map{border-radius:1rem;box-shadow:0 18px 50px #0008}.stats b{color:var(--a);font-size:2.6rem}
  .sky{position:relative;overflow:hidden;width:100vw;margin:0 0 1.5rem calc(50% - 50vw);height:${calm ? "190px" : "min(70vh,520px)"};min-height:${calm ? 0 : 320}px;background:linear-gradient(#152747,#4b4a73 38%,#c97b72 66%,#f6c58a 85%)}
  .sky h1{position:absolute;left:6vw;right:6vw;top:${calm ? "1.4rem" : "14%"};margin:0;color:#fff6e6;font-size:clamp(1.8rem,${calm ? "3.5vw,2.6rem" : "6vw,4.6rem"});font-weight:600;line-height:1.05;max-width:16ch;text-shadow:0 3px 24px #0009;z-index:3}
  .sky .land{position:absolute;bottom:-2px;width:104%;left:-2%;height:62%}
  .sun{position:absolute;right:18%;bottom:24%;width:110px;aspect-ratio:1;border-radius:50%;background:#ffe3ac;box-shadow:0 0 60px 30px #ffcf8a88,0 0 180px 90px #f59a6a55}
  .mist{position:absolute;left:-30%;width:160%;height:60px;bottom:14%;background:radial-gradient(closest-side,#f3dccb66,transparent);animation:drift 24s ease-in-out infinite alternate}
  .fly{position:absolute;left:-90px;animation:fly linear infinite;z-index:2}
  .fly svg{display:block;width:100%;fill:#1a1b33;animation:flap ease-in-out infinite alternate}
  .fly.near{fill:#0b1418}.fly.near svg{fill:#0b1418}
  .spark{position:absolute;width:4px;height:4px;border-radius:50%;background:#ffe9a0;box-shadow:0 0 8px 3px #ffd36b99;animation:glow 5s ease-in-out infinite alternate;z-index:2}
  .hero-land{animation:zoom 30s ease-in-out infinite alternate;transform-origin:50% 100%}
  @keyframes fly{0%{transform:translate(0,0)}50%{transform:translate(55vw,-40px)}100%{transform:translate(calc(100vw + 180px),10px)}}
  @keyframes flap{from{transform:scaleY(1)}to{transform:scaleY(-.45)}}
  @keyframes drift{to{transform:translateX(18%)}}@keyframes zoom{to{transform:scale(1.08)}}
  @keyframes glow{from{opacity:.1;transform:translate(0,0)}to{opacity:1;transform:translate(18px,-24px)}}
  @media(prefers-reduced-motion:reduce){.sky *{animation:none!important}.fly{left:var(--x)}}
  ${calm ? ".sky *{animation:none!important}.fly,.spark{display:none}" : ""}
  @media print{.sky{height:auto;width:auto;margin:0;background:none}.sky>:not(h1){display:none}.sky h1{position:static;color:#000;text-shadow:none}}`;
  document.head.insertAdjacentHTML("beforeend", `<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:wght@600;700&family=Source+Sans+3:wght@400;600&display=swap"><style>${css}</style>`);

  // Mountain ridge as a smooth polygon; pines as overlapping triangles.
  const ridge = (color, pts) => `<path fill="${color}" d="M0 300L${pts}L1200 300Z"/>`;
  const pines = (color, base, size, step) => {
    let d = "";
    for (let x = 0, i = 0; x <= 1200; x += step, i++) {
      const h = size * (.6 + (i * 37 % 41) / 60), y = base + Math.sin(i / 7) * 12, w = h * .28;
      d += `M${x} ${y - h}L${x + w * .6} ${y - h * .55}H${x + w * .3}L${x + w} ${y - h * .15}H${x - w}L${x - w * .3} ${y - h * .55}H${x - w * .6}Z`;
    }
    return `<path fill="${color}" d="${d}M0 300V${base}L200 ${base - 8}L500 ${base + 6}L850 ${base - 10}L1200 ${base}V300Z"/>`;
  };
  const land = `<svg class="land hero-land" viewBox="0 0 1200 300" preserveAspectRatio="xMidYMax slice" aria-hidden="true">`
    + ridge("#7d6286", "0 170L150 90L260 150L420 55L560 150L720 95L880 165L1040 70L1200 150")
    + ridge("#4c4a6b", "0 210L190 140L330 200L520 125L700 205L900 140L1060 200L1200 160")
    + pines("#27424c", 235, 55, 17) + pines("#0f2027", 285, 80, 23) + `</svg>`;

  // Two flocks: small far birds and larger near ones.
  const wing = `<svg viewBox="0 0 60 24" aria-hidden="true"><path d="M0 8Q17-2 27 12Q30 9 33 12Q43-2 60 8Q44 8 34 18L30 22L26 18Q16 8 0 8Z"/></svg>`;
  const birds = Array.from({length: 18}, (_, i) => {
    const near = i < 4, w = near ? 56 + i * 9 : 18 + (i * 7) % 20, dur = near ? 13 + i * 2 : 24 + (i * 5) % 14;
    return `<span class="fly${near ? " near" : ""}" style="--x:${5 + i * 5}%;top:${8 + (i * 17) % 48}%;width:${w}px;animation-duration:${dur}s;animation-delay:-${(i * 3.7) % dur}s">${wing.replace("<svg ", `<svg style="animation-duration:${near ? .55 : .35 + (i % 4) * .06}s" `)}</span>`;
  }).join("");
  const sparks = Array.from({length: 14}, (_, i) => `<i class="spark" style="left:${(i * 53) % 97}%;bottom:${4 + (i * 13) % 24}%;animation-delay:-${i * .7}s"></i>`).join("");

  const h1 = document.querySelector("h1"), sky = document.createElement("div");
  sky.className = "sky";
  sky.innerHTML = `<div class="sun"></div>${land}<div class="mist"></div>${birds}${sparks}`;
  document.body.prepend(sky);
  if (h1) sky.prepend(h1);
})();
