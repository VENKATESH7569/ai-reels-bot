import * as T from "three";
const plan = JSON.parse(process.argv[2]);
const { sin: S, cos: C, PI: P, max, min } = Math,
  tau = P * 2,
  scene = new T.Group(),
  cam = new T.PerspectiveCamera(40, 9 / 16, 0.03, 40);
function group(parent, x = 0, y = 0, z = 0) {
  let a = new T.Group();
  parent.add(a);
  a.position.set(x, y, z);
  return a;
}
const gold = "#ffb332",
  bronze = "#af4d16",
  cream = "#fff0bc",
  red = "#ba1831",
  blue = "#127688",
  dark = "#2c1421",
  stone = "#393552",
  gem = "#00b5b7",
  sun = "#ffeb94";
const sphere = new T.SphereGeometry(1, 12, 9),
  cube = new T.BoxGeometry();
function mesh(g, geo, c, x, y, z, a = 1, b = a, d = a) {
  let m = new T.Mesh(geo, new T.MeshBasicMaterial({ color: c }));
  m.position.set(x, y, z);
  m.scale.set(a, b, d);
  g.add(m);
  return m;
}
const ball = (g, c, ...v) => mesh(g, sphere, c, ...v),
  box = (g, c, ...v) => mesh(g, cube, c, ...v);
function cyl(g, c, x, y, z, r, h, u = r, n = 32) {
  return mesh(g, new T.CylinderGeometry(u, r, h, n), c, x, y, z);
}
function ring(g, c, x, y, z, r, w, flat = true) {
  let m = mesh(g, new T.TorusGeometry(r, w, 6, 28), c, x, y, z);
  if (flat) m.rotation.x = P / 2;
  return m;
}
function beads(g, c, y, r, sz, n = 22) {
  for (let i = 0; i < n; i++)
    ball(g, c, r * S((tau * i) / n), y, r * C((tau * i) / n), sz);
}
function crown(h, r) {
  let g = group(h, 0, 0.22, 0);
  g.scale.setScalar(r);
  cyl(g, gold, 0, 0.049, 0, 0.136, 0.11, 0.103);
  cyl(g, bronze, 0, 0.15, 0, 0.105, 0.133, 0.028);
  for (let i = 0; i < 7; i++)
    ring(g, gold, 0, 0.105 + i * 0.02, 0, 0.108 - 0.012 * i, 0.009);
  for (let i = 0; i < 14; i++) {
    let m = group(g);
    m.rotation.y = (tau * i) / 14;
    ball(m, gold, 0, 0.052, 0.121, 0.027, 0.055, 0.015);
    ball(m, i % 2 ? gem : red, 0, 0.05, 0.134, 0.015, 0.024, 0.008);
  }
  beads(g, cream, 0.007, 0.14, 0.009, 40);
  ring(g, gold, 0, 0, 0, 0.136, 0.009);
  ball(g, gold, 0, 0.221, 0, 0.04);
  ball(g, red, 0, 0.255, 0, 0.019, 0.032, 0.019);
}
function actor(kind, skin, pants, scale) {
  let hero = kind === "lion",
    kid = ["boy", "infant", "vamana"].includes(kind);
  let h = rig(skin, pants, hero);
  let g = h.group;
  scene.add(g);
  g.scale.setScalar(scale);
  let f = h.head,
    b = h.spine;
  if (kid) {
    f.scale.setScalar(1.19);
    ball(f, dark, 0, 0.296, -0.06, 0.082);
    ring(f, gold, 0, 0.247, -0.06, 0.062, 0.012);
  } else if (!["sage", "father", "shiva", "mother", "monkey"].includes(kind))
    crown(f, hero ? 1.33 : 1.04);
  if (hero) {
    let a = group(f, 0, 0.11, 0);
    for (let j = 0; j < 2; j++)
      for (let i = 0; i < 25; i++) {
        let u = (tau * i) / 25,
          m = group(a);
        m.rotation.z = u;
        let p = ball(
          m,
          j ? (i % 2 ? "#ae4b19" : "#d77923") : i % 2 ? "#612124" : "#8d3519",
          0,
          0.202 - j * 0.037,
          -0.048 + j * 0.086,
          0.052,
          0.122 + 0.035 * S(7 * u),
          0.071,
        );
        p.rotation.z = 0.25;
      }
    ball(a, "#e88d39", 0, 0, 0.07, 0.161, 0.17, 0.137);
    for (let s of [-1, 1]) {
      ball(a, skin, s * 0.14, 0.103, 0.052, 0.061, 0.061, 0.034);
      ball(a, dark, s * 0.14, 0.103, 0.082, 0.035, 0.035, 0.016);
      ball(a, cream, s * 0.088, -0.047, 0.144, 0.072, 0.084, 0.044);
      ball(a, "#df8124", s * 0.095, 0.007, 0.152, 0.057, 0.048, 0.045);
      let e = ball(a, dark, s * 0.061, 0.02, 0.195, 0.039, 0.021, 0.013);
      e.rotation.z = s * 0.25;
      ball(a, sun, s * 0.06, 0.02, 0.205, 0.025, 0.014, 0.008).rotation.z =
        s * 0.25;
      ball(a, dark, s * 0.06, 0.02, 0.213, 0.009, 0.013, 0.004);
      ball(a, bronze, s * 0.061, 0.047, 0.192, 0.056, 0.014, 0.018).rotation.z =
        s * 0.35;
      ball(a, cream, s * 0.037, -0.059, 0.211, 0.052, 0.042, 0.043);
      cyl(a, cream, s * 0.043, -0.1, 0.231, 0.001, 0.048, 0.011);
      for (let j = 0; j < 3; j++)
        ball(
          a,
          bronze,
          s * (0.036 + 0.012 * j),
          -0.067 + 0.01 * j,
          0.252,
          0.003,
        );
    }
    ball(a, cream, 0, -0.108, 0.175, 0.076, 0.044, 0.055);
    ball(a, dark, 0, -0.09, 0.213, 0.07, 0.02, 0.024);
    ball(a, "#f7a541", 0, 0.008, 0.194, 0.039, 0.066, 0.032);
    ball(a, dark, 0, -0.035, 0.235, 0.038, 0.02, 0.022);
    for (let s of [-1, 1])
      ball(a, cream, s * 0.014, 0.104, 0.181, 0.006, 0.042, 0.012).rotation.z =
        -s * 0.14;
    ball(a, red, 0, 0.102, 0.191, 0.006, 0.031, 0.01);
    b.scale.x = 1.17;
  } else {
    for (let s of [-1, 1]) {
      ball(f, cream, s * 0.011, 0.169, 0.113, 0.004, 0.025, 0.006).rotation.z =
        -s * 0.17;
      if (["king", "guard", "father"].includes(kind)) {
        ball(f, dark, s * 0.033, 0.057, 0.115, 0.043, 0.012, 0.012).rotation.z =
          -s * 0.25;
        ball(f, dark, s * 0.068, 0.055, 0.1, 0.03, 0.01, 0.011).rotation.z =
          s * 0.53;
        ball(f, dark, s * 0.042, 0.151, 0.105, 0.037, 0.007, 0.01).rotation.z =
          s * 0.25;
      }
    }
    ball(f, red, 0, 0.167, 0.117, 0.004, 0.019, 0.004);
  }
  for (let s of [-1, 1]) {
    ring(f, gold, s * (hero ? 0.17 : 0.113), 0.059, 0.018, 0.024, 0.006, false);
    ball(f, gold, s * (hero ? 0.17 : 0.113), 0.028, 0.019, 0.011);
    let { sh, el } = h.arm[s < 0 ? "L" : "R"];
    for (let i of [-1, 0, 1]) {
      ring(sh, gold, 0, -0.127 + i * 0.017, 0, 0.055, 0.009);
      ring(el, gold, 0, -0.21 + i * 0.014, 0, 0.036, 0.007);
    }
    ball(sh, red, 0, -0.127, 0.058, 0.017);
    if (hero) ball(sh, skin, 0, -0.052, 0, 0.079, 0.105, 0.078);
  }
  for (let j = 0; j < (kid ? 1 : 3); j++)
    for (let i = -12; i <= 12; i++) {
      let u = i / 12;
      ball(
        b,
        j === 2
          ? i % 5
            ? cream
            : red
          : j === 1
            ? gold
            : kid
              ? "#843621"
              : gold,
        0.147 * u,
        0.404 - j * 0.058 + 0.097 * u * u,
        0.127 - 0.08 * u * u,
        j === 2 ? 0.024 : 0.011,
      );
    }
  ball(b, gold, 0, 0.39, 0.136, 0.029, 0.036, 0.009);
  ball(b, gem, 0, 0.39, 0.146, 0.015, 0.019, 0.006);
  for (let i = 0; i < 3; i++)
    ring(b, gold, 0, 0.012 + i * 0.02, 0, 0.174, 0.012).scale.y = 0.74;
  ball(b, gold, 0, 0.032, 0.138, 0.047, 0.048, 0.016);
  ball(b, red, 0, 0.032, 0.155, 0.024);
  for (let i = -4; i <= 4; i++)
    ball(
      b,
      i % 2 ? pants : bronze,
      i * 0.027,
      -0.142,
      0.119,
      0.024,
      0.16,
      0.024,
    ).rotation.z = i * 0.08;
  if (!kid) {
    ball(b, red, 0, 0.047, -0.143, 0.253, 0.49, 0.035);
    for (let s of [-1, 1])
      ball(b, gold, s * 0.196, 0.43, 0.001, 0.086, 0.043, 0.08);
  }
  details(h, kind);
  return h;
}
const hall = group(scene);
ball(scene, blue, 0, 0, 0, 22);
box(hall, "#372845", 0, -0.069, 0, 23, 0.13, 23);
for (let i = 0; i < 9; i++)
  ring(hall, i % 3 ? bronze : gold, 0, 0.001, 0, 0.56 + 0.32 * i, 0.009);
for (let i = 0; i < 28; i++) {
  let p = group(hall);
  p.rotation.y = (tau * i) / 28;
  ball(p, "#a35032", 0, 0, 1.53, 0.114, 0.005, 0.43);
}
function column(g, x, z, r, h, c) {
  let a = group(g, x, 0, z);
  cyl(a, c, 0, h / 2, 0, r, h, r, 16);
  for (let y of [0.035, 0.17, 0.24, h - 0.24, h - 0.17, h - 0.035])
    cyl(
      a,
      y === 0.17 || y === h - 0.17 ? gold : bronze,
      0,
      y,
      0,
      r * 1.28,
      0.064,
    );
  for (let j = 0; j < 12; j++) {
    let p = group(a);
    p.rotation.y = (tau * j) / 12;
    box(p, bronze, 0, h / 2, r, 0.014, h - 0.47, 0.017);
    ball(p, gold, 0, 0.32, r, 0.033, 0.093, 0.034);
  }
  return a;
}
for (let s of [-1, 1]) {
  for (let z = -5; z < 2; z += 2) column(hall, 2.36 * s, z, 0.24, 5, stone);
  column(hall, s * 1.31, -2.65, 0.176, 3.25, blue);
  for (let i = 0; i < 6; i++) {
    let x = s * (1.05 + i * 0.32);
    cyl(hall, dark, x, 1, -5, 0.17, 2);
    cyl(hall, bronze, x, 2.25, -5, 0.24, 0.52 + 0.3 * S(i), 0);
  }
  for (let z of [-2, -0.8, 0.85]) {
    let g = group(hall, s * (z == -2 ? 0.93 : 1.78), 0, z);
    cyl(g, gold, 0, 0.29, 0, 0.072, 0.58, 0.027);
    cyl(g, gold, 0, 0.625, 0, 0.038, 0.096, 0.142);
    for (let j = -1; j <= 1; j++)
      ball(g, sun, 0.086 * j, 0.73, 0, 0.024, 0.064, 0.024);
  }
}
for (let j = 0; j < 4; j++)
  ring(
    hall,
    j % 2 ? gold : bronze,
    0,
    2.55,
    -2.65,
    1.2 + 0.061 * j,
    0.04,
    false,
  );
for (let i = -20; i <= 20; i++) {
  let u = i * 0.076;
  ball(
    hall,
    gold,
    1.37 * S(u),
    2.55 + 1.37 * C(u),
    -2.64,
    0.055,
    0.123,
    0.06,
  ).rotation.z = -u;
}
const pillar = column(scene, 0, 0, 0.305, 3.7, "#7e5978");
let crack = group(scene, 0, 0, 0.31);
for (let i = 0; i < 23; i++) {
  let x = 0.034 * S(i * 2),
    dx = 0.034 * S(i * 2 + 2) - x;
  box(
    crack,
    sun,
    x + dx / 2,
    i * 0.15,
    0,
    0.021,
    Math.hypot(0.15, dx) + 0.012,
    0.021,
  ).rotation.z = -Math.atan2(dx, 0.15);
}
const halo = group(scene);
for (let j = 0; j < 4; j++)
  ring(halo, j % 2 ? gold : sun, 0, 0, 0, 0.42 + j * 0.042, 0.01, false);
for (let i = 0; i < 40; i++) {
  let a = group(halo);
  a.rotation.z = (i * tau) / 40;
  ball(a, i % 2 ? gold : sun, 0, 0.585, 0, 0.024, i % 2 ? 0.087 : 0.163, 0.014);
}

// Original articulated mesh. Coordinates in metres, facing +Z.
function rig(skin, pants, lion) {
  const root = group(scene),
    spine = group(root, 0, 0.97),
    head = group(spine, 0, 0.58),
    arm = {},
    leg = {},
    eyes = [];
  ball(spine, skin, 0, 0.315, 0, 0.207, 0.22, 0.124);
  cyl(spine, skin, 0, 0.17, 0, 0.153, 0.34, 0.181).scale.z = 0.65;
  cyl(spine, skin, 0, 0.511, 0, 0.06, 0.17);
  ball(spine, pants, 0, -0.035, 0, 0.181, 0.112, 0.117);
  if (!lion) {
    ball(head, skin, 0, 0.127, 0, 0.119, 0.146, 0.114);
    ball(head, skin, 0, 0.065, 0.028, 0.094, 0.083, 0.082);
    ball(head, dark, 0, 0.204, -0.023, 0.129, 0.106, 0.134);
    ball(head, skin, 0, 0.093, 0.116, 0.014, 0.023, 0.017);
    ball(head, "#883738", 0, 0.052, 0.111, 0.029, 0.006, 0.005);
  }
  for (let s of [-1, 1]) {
    if (!lion) {
      ball(head, skin, 0.116 * s, 0.095, 0, 0.023, 0.038, 0.02);
      let eye = group(head, 0.043 * s, 0.119, 0.104);
      eyes.push(eye);
      ball(eye, cream, 0, 0, 0, 0.026, 0.017, 0.012);
      ball(eye, dark, 0, 0, 0.009, 0.012, 0.014, 0.006);
      ball(eye, "#ffffff", -0.004, 0.005, 0.015, 0.004);
      ball(
        head,
        dark,
        0.045 * s,
        0.148,
        0.104,
        0.035,
        0.006,
        0.006,
      ).rotation.z = -0.11 * s;
    }
    let sh = group(spine, s * 0.2, 0.43),
      el = group(sh, 0, -0.27);
    arm[s < 0 ? "L" : "R"] = { sh, el };
    ball(sh, skin, 0, -0.116, 0, 0.062, 0.184, 0.062);
    cyl(el, skin, 0, -0.119, 0, 0.033, 0.247, 0.048);
    ball(el, skin, 0, 0, 0, 0.048);
    ball(el, skin, 0, -0.276, 0, 0.04, 0.061, 0.028);
    for (let i = -1; i <= 1; i++)
      ball(el, skin, 0.019 * i, -0.321, 0.005, 0.011, 0.034, 0.012);
    ball(el, skin, -s * 0.035, -0.272, 0.013, 0.014, 0.038, 0.015).rotation.z =
      -s * 0.43;
    let hip = group(root, s * 0.087, 0.925),
      knee = group(hip, 0, -0.43);
    leg[s < 0 ? "L" : "R"] = { hip, knee };
    ball(hip, pants, 0, -0.17, 0, 0.094, 0.294, 0.102);
    cyl(knee, pants, 0, -0.194, 0, 0.046, 0.414, 0.077);
    ring(knee, gold, 0, -0.397, 0, 0.048, 0.009);
    ball(knee, skin, 0, -0.445, 0.049, 0.056, 0.051, 0.109);
  }
  return { group: root, head, spine, eyes, arm, leg };
}
function details(h, k) {
  const f = h.head,
    b = h.spine;
  if (["mother", "sita", "guardess"].includes(k)) {
    ball(f, dark, 0, 0.028, -0.106, 0.134, 0.268, 0.073);
    cyl(b, red, 0, -0.429, 0, 0.211, 0.87, 0.14);
    ring(b, gold, 0, -0.856, 0, 0.213, 0.012);
    ball(b, red, 0, 0.286, 0.079, 0.224, 0.19, 0.073);
    ball(b, gold, 0, 0.284, 0.153, 0.023, 0.243, 0.013).rotation.z = 0.61;
  }
  if (k === "krishna") {
    let p = group(f, -0.066, 0.421);
    p.rotation.z = 0.49;
    ball(p, "#178758", 0, 0.066, 0, 0.054, 0.102, 0.014);
    ball(p, blue, 0, 0.089, 0.01, 0.04, 0.055, 0.01);
    ball(p, "#182b73", 0, 0.1, 0.019, 0.022, 0.027, 0.005);
  }
  if (["sage", "shiva", "father"].includes(k)) {
    ball(f, dark, 0, 0.303, -0.032, 0.096, 0.086, 0.083);
    ring(f, gold, 0, 0.26, -0.032, 0.084, 0.009);
    if (k === "sage") ball(f, cream, 0, 0.01, 0.077, 0.087, 0.104, 0.057);
    if (k === "shiva") {
      ball(f, cream, 0.084, 0.322, 0.059, 0.048);
      ball(f, dark, 0.104, 0.34, 0.07, 0.044);
      ring(b, blue, 0, 0.536, 0, 0.064, 0.019);
    }
  }
  if (["monkey", "hanuman", "varaha"].includes(k)) {
    ball(
      f,
      k === "varaha" ? dark : "#e29963",
      0,
      0.068,
      0.112,
      0.089,
      0.056,
      0.074,
    );
    if (k === "varaha")
      for (let s of [-1, 1])
        cyl(f, cream, 0.072 * s, 0.082, 0.164, 0.014, 0.097, 0);
    else {
      ring(b, "#ad5425", -0.22, -0.057, -0.2, 0.32, 0.023, false);
      ball(f, dark, 0, 0.092, 0.18, 0.029, 0.013, 0.012);
    }
  }
}
const looks = {
  krishna: ["#488dda", gold, 0.91],
  rama: ["#4a9ac2", "#f88418", 1.05],
  vishnu: ["#387bc6", gold, 1.07],
  shiva: ["#7194ae", bronze, 1.09],
  hanuman: ["#c07a48", red, 1.05],
  lion: ["#efad51", "#ef6820", 1.19],
  boy: ["#dc8855", "#ee6a16", 0.63],
  infant: ["#488dda", gold, 0.44],
  vamana: ["#549ed4", gold, 0.66],
  king: ["#aa5036", "#52265d", 1.09],
  sita: ["#cf865c", red, 0.94],
  mother: ["#c48056", blue, 0.97],
  sage: ["#ad603a", bronze, 0.96],
  balarama: ["#e69b63", blue, 1.02],
  varaha: ["#554c78", gold, 1.12],
  guard: ["#984633", dark, 1.04],
  guardess: ["#8b463c", blue, 1.08],
  father: ["#a45c33", cream, 1],
  prince: ["#c27548", gold, 1],
  monkey: ["#bf7347", red, 0.87],
};
function creature(k) {
  const root = group(scene),
    head = group(root),
    parts = [];
  if (k === "crocodile") {
    ball(root, "#346041", 0, 0, 0, 0.43, 0.115, 0.18);
    ball(head, "#537949", 0.38, 0, 0, 0.27, 0.087, 0.136);
    for (let j of [-1, 1]) {
      ball(head, sun, 0.34, 0.084, 0.081 * j, 0.027);
      ball(head, dark, 0.355, 0.088, 0.092 * j, 0.017);
    }
    for (let i = 0; i < 8; i++)
      parts.push(
        ball(
          root,
          "#365f3a",
          -0.32 - 0.047 * i,
          0,
          0,
          0.088,
          0.079 - 0.007 * i,
          0.098 - 0.009 * i,
        ),
      );
  } else if (k === "matsya") {
    ball(root, blue, 0, 0, 0, 0.58, 0.29, 0.26);
    for (let s of [-1, 1]) {
      ball(root, gold, 0.38, 0.08, 0.22 * s, 0.052);
      ball(root, dark, 0.394, 0.08, 0.252 * s, 0.032);
      parts.push(ball(root, gold, -0.63, 0.106 * s, 0, 0.215, 0.082, 0.062));
    }
    cyl(root, gold, 0.39, 0.28, 0, 0.05, 0.237, 0.001);
  } else if (k === "kurma") {
    ball(root, "#516438", 0, 0, 0, 0.56, 0.27, 0.41);
    ball(head, "#78944c", 0.58, 0.014, 0, 0.164);
    for (let s of [-1, 1]) {
      ball(head, dark, 0.658, 0.04, 0.118 * s, 0.029);
      for (let i of [-1, 1])
        parts.push(
          ball(
            root,
            "#809257",
            0.337 * i,
            -0.035,
            s * 0.43,
            0.109,
            0.049,
            0.201,
          ),
        );
    }
  } else if (k === "elephant") {
    ball(root, "#706e8e", 0, 0, 0, 0.54, 0.45, 0.39);
    ball(head, "#8d839f", 0.4, 0.13, 0, 0.323);
    for (let s of [-1, 1]) {
      ball(head, "#806c91", 0.312, 0.14, 0.269 * s, 0.17, 0.235, 0.136);
      ball(head, dark, 0.61, 0.165, 0.197 * s, 0.038);
      for (let i of [-1, 1])
        parts.push(
          cyl(root, "#696581", 0.26 * i, -0.42, 0.183 * s, 0.093, 0.49),
        );
    }
    for (let i = 0; i < 12; i++)
      ball(
        head,
        "#99849f",
        0.665 + 0.002 * i * i,
        0.088 - i * 0.046,
        0,
        0.102 - 0.004 * i,
      );
  } else {
    for (let i = 0; i < 14; i++)
      parts.push(
        ball(root, "#352a58", 0, -0.72 + i * 0.077, 0, 0.12, 0.13, 0.12),
      );
    ball(head, "#372453", 0, 0.352, 0, 0.235, 0.292, 0.129);
    ball(head, "#554075", 0, 0.48, 0.128, 0.149, 0.091, 0.187);
    for (let s of [-1, 1]) ball(head, sun, s * 0.086, 0.506, 0.267, 0.025);
  }
  return { group: root, head, parts, animal: true };
}
const cast = plan.cast.map((k) =>
  looks[k] ? actor(k, ...looks[k]) : creature(k),
);
hall.visible = plan.location === "palace";
pillar.visible = plan.prop === "pillar";
pillar.position.x = 0.49;
crack.position.x = 0.49;
const outdoor = group(scene);
outdoor.visible = !hall.visible;
box(
  outdoor,
  plan.location === "sea" ? blue : "#435538",
  0,
  -0.07,
  0,
  24,
  0.12,
  22,
);
for (let j = 0; j < 16; j++) {
  let x = 1.43 + (j % 5) * 0.56,
    z = -0.72 - j * 0.27;
  if (plan.location === "grove") {
    cyl(outdoor, "#663b2d", j % 2 ? x : -x, 1, z, 0.11, 2.46);
    for (let m = 0; m < 4; m++)
      ball(
        outdoor,
        m % 2 ? "#096554" : "#688738",
        (j % 2 ? x : -x) + 0.53 * C(j + m),
        2.53 + 0.43 * S(j + m),
        z,
        0.81,
        0.63,
        0.84,
      );
  } else
    ball(
      outdoor,
      "#443761",
      j % 2 ? x : -x,
      -0.1,
      z - 5,
      1.53,
      1.47 + 0.84 * S(j),
      1.6,
    );
}
const prop = group(scene);
if (plan.prop === "bow") {
  mesh(
    prop,
    new T.TorusGeometry(0.42, 0.021, 8, 36, P),
    gold,
    0,
    0,
    0,
  ).rotation.z = -P / 2;
  box(prop, cream, 0, 0, 0, 0.008, 0.84, 0.008);
}
if (plan.prop === "pot") {
  ball(prop, bronze, 0, 0, 0, 0.144, 0.15, 0.144);
  ring(prop, gold, 0, 0.12, 0, 0.103, 0.021);
}
if (plan.prop === "lotus")
  for (let j = 0; j < 10; j++)
    ball(
      prop,
      "#ff4886",
      0.06 * S(j * 2.4),
      0,
      0.06 * C(j * 2.4),
      0.035,
      0.075,
      0.034,
    ).rotation.z = -0.72 * S(j * 2.4);
if (["discus", "ring", "rope"].includes(plan.prop))
  ring(prop, gold, 0, 0, 0, plan.prop === "ring" ? 0.055 : 0.162, 0.018, false);
if (plan.prop === "conch") {
  ball(prop, cream, 0, 0, 0, 0.074, 0.109, 0.081);
  ring(prop, gold, 0, 0, 0.077, 0.048, 0.009, false);
}
if (plan.prop === "flute")
  cyl(prop, gold, 0, 0, 0, 0.017, 0.57).rotation.z = 1.4;
if (["mountain", "bridge", "earth", "fruit", "vision"].includes(plan.prop)) {
  let r = {
    mountain: 1.13,
    bridge: 0.33,
    earth: 0.27,
    fruit: 0.079,
    vision: 0.35,
  }[plan.prop];
  ball(
    prop,
    plan.prop === "fruit" ? gold : plan.prop === "earth" ? blue : "#626344",
    0,
    0,
    0,
    r,
    r * 0.81,
    r,
  );
  for (let i = 0; i < 10; i++)
    ball(
      prop,
      "#4e9045",
      r * 0.67 * S(i * 2),
      r * 0.59,
      r * 0.51 * C(i * 2),
      r * 0.29,
    );
}
const boat = group(scene);
boat.visible = plan.prop === "boat";
if (boat.visible) {
  cyl(boat, bronze, 0, 0.107, 0, 0.39, 0.21, 0.58).scale.z = 0.52;
  cyl(boat, gold, 0, 0.22, 0, 0.58, 0.035).scale.z = 0.52;
  cyl(boat, dark, 0, 0.66, 0, 0.024, 0.94);
  for (let j = 0; j < 14; j++)
    box(
      boat,
      cream,
      0.018 * j,
      0.999 - 0.047 * j,
      0,
      0.035 * j + 0.05,
      0.049,
      0.034,
    );
}
if (plan.prop === "poison") {
  cyl(prop, gold, 0, 0, 0, 0.051, 0.088, 0.116);
  ball(prop, "#692ee6", 0, 0.046, 0, 0.103, 0.038, 0.103);
}
if (plan.prop === "ganga") {
  for (let i = 0; i < 12; i++)
    ball(prop, i % 2 ? gem : cream, 0.013 * i, 1, 0, 0.024, 1.14, 0.023);
}
const motes = Array.from({ length: 43 }, (_, i) =>
  ball(scene, i % 3 ? gold : sun, 0, 0, 0, 0.009, 0.02, 0.007),
);

const ease = (x) => {
  let y = min(1, max(0, x));
  return y * y * (3 - 2 * y);
};
function shot(seconds) {
  const { gesture: g, beat, location } = plan,
    u = plan.offset + (plan.span * seconds * plan.fps) / (plan.frames - 1);
  const t = seconds + plan.start,
    q = ease((u - 0.13) / 0.62),
    s = S(t * 2.8),
    step = S(9 * t);
  const two = cast.length > 1,
    wide =
      two ||
      pillar.visible ||
      ["leap", "walk", "grow", "lift", "dance", "fly"].includes(g);
  let height = 0;
  halo.visible = false;
  for (let [i, h] of cast.entries()) {
    let k = plan.cast[i],
      side = i ? 1 : -1,
      scale = looks[k]?.[2] || 1,
      act = i
        ? g === "embrace"
          ? "embrace"
          : g === "give"
            ? "receive"
            : "listen"
        : g;
    let root = h.group,
      move = act === "walk" || act === "dance";
    let x = side * (two ? 0.455 : pillar.visible ? 0.39 : 0),
      z = 0,
      y = 0;
    if (act === "walk") {
      x -= 0.36 * (1 - q);
      z = -0.8 * (1 - q);
      y = 0.032 * Math.abs(step);
    }
    if (g === "bless" && plan.cast[1] === "boy") x = side * 0.27;
    if (act === "embrace") x *= 1 - 0.56 * q;
    if (act === "grow") scale *= 0.7 + 0.64 * q;
    if (act === "shrink") scale *= 1 - 0.55 * q;
    if (act === "leap" || act === "fly") {
      y = (act === "fly" ? 0.63 : 0.64 * S(P * u)) + 0.045 * s;
      x += 0.5 * (q - 0.5);
    }
    root.rotation.y = two
      ? -side * (0.69 + 0.18 * S(t))
      : pillar.visible
        ? 0.89
        : 0.23 * S(1.2 * t);
    if (h.animal) {
      y += 0.74 + 0.12 * S(t * 2);
      root.rotation.y = i ? P + 0.33 : -0.25;
      if (k === "crocodile") {
        y = 0.31;
        x = 0.54;
      }
      if (k === "matsya" && boat.visible) {
        x = 0.48;
        scale = 0.69;
        y = 0.33;
      }
      if (k === "kurma") y = 0.34 + 0.062 * s;
      if (k === "serpent") root.rotation.y = 0;
      h.head.rotation.z = 0.14 * s;
      h.parts.forEach((a, j) => {
        a.rotation.z = 0.54 * S(4 * t + j * 2);
        if (k === "serpent") a.position.x = 0.08 * S(t * 3 + j * 0.4);
      });
    } else {
      let prayer = act === "pray",
        reach = ["give", "receive", "lift", "bless", "strike"].includes(act);
      let high = act === "lift",
        bend = act === "bow" || prayer;
      h.spine.rotation.set(
        0.023 * s + (bend ? 0.39 * S(u * P) : 0) + (act === "fly" ? 0.65 : 0),
        0.09 * s,
        act === "dance" ? 0.21 * s : 0,
      );
      h.head.rotation.set(
        (bend ? 0.23 : 0.04) * s + (i ? 0.09 : -0.09) + 0.19 * (1 - scale),
        0.2 * S(t * 1.4) + (act === "look" ? 0.57 * (q - 0.5) : 0),
        0.052 * s,
      );
      for (let eye of h.eyes)
        eye.scale.y = 1 - 0.95 * Math.pow(max(0, C(2.43 * t)), 74);
      for (let sign of [-1, 1]) {
        let key = sign < 0 ? "L" : "R",
          a = h.arm[key],
          l = h.leg[key];
        let f = 0.17 + 0.1 * s,
          out = 0.16,
          b = 0.27 + 0.08 * s;
        if (move) {
          f = 0.13 - sign * 0.5 * step;
          l.hip.rotation.x = sign * 0.5 * step;
          l.knee.rotation.x = max(0, sign * S(9 * t - 0.62)) * 0.55;
        }
        if (prayer) {
          f = 0.32;
          out = 0.18;
          b = 2.1;
        }
        if (act === "speak") {
          b = 0.69 + 0.36 * S(3 * t + sign);
          out = 0.32 + 0.17 * s * sign;
        }
        if (act === "leap" || act === "fly") {
          f = sign === 1 ? 1.64 : -0.56;
          out = 0.47;
          l.hip.rotation.x = -0.73 * sign;
          l.knee.rotation.x = 0.71;
        }
        if (act === "dance" || act === "embrace") {
          out = act === "dance" ? 1.47 + 0.53 * s : 0.69;
          f = 1.25 * q;
        }
        if (reach && (sign === -side || high)) {
          f = 0.28 + q * (high ? 2.53 : 1.04);
          b = 0.22 + 0.44 * (1 - q);
          if (act === "strike") {
            let hit = ease((u - 0.42) / 0.12) - ease((u - 0.71) / 0.27);
            f = 0.12 + hit * 1.45;
            b = 1.38 * (1 - hit);
          }
          if (act === "bless") {
            f = 1.37 - 0.8 * q;
            b = 0.22;
          }
        }
        if (plan.prop === "poison" && beat === 7) {
          f = 0.65 + q * 0.34;
          b = 0.68 + q * 1.32;
          out = -0.24;
        }
        if (plan.prop === "mountain" && k === "krishna") {
          f = 2.8 + 0.12 * q;
          b = 0.23;
        }
        a.sh.rotation.set(-f, prayer ? -sign * 0.73 : 0, out * sign);
        a.el.rotation.x = -b;
      }
    }
    root.scale.setScalar(scale);
    root.position.set(x, y, z);
    height = max(
      height,
      y + (h.animal ? 0.86 : scale * (k === "lion" ? 2.08 : 1.99)),
    );
    if (
      [
        "shiva",
        "krishna",
        "lion",
        "rama",
        "vishnu",
        "hanuman",
        "vamana",
        "varaha",
        "balarama",
      ].includes(k)
    ) {
      halo.visible = true;
      halo.position.set(x, y + 1.67 * scale, z - 0.36);
      halo.scale.setScalar(scale * 0.89);
      halo.rotation.z = t * 0.1;
    }
  }
  let hero = cast[0];
  // Close the remaining gap between a blessing hand and a child's crown.
  if (g === "bless" && !hero.animal && plan.cast[1] === "boy") {
    const { sh, el } = hero.arm.R;
    const V = T.Vector3;
    hero.group.updateMatrixWorld(true);
    const vector = cast[1].head
      .localToWorld(new V(0, 0.335, -0.036))
      .sub(sh.getWorldPosition(new V()));
    let length = vector.length(),
      along = vector.normalize(),
      scale = hero.group.scale.x;
    const upper = 0.27 * scale,
      lower = 0.3 * scale;
    const projection =
      (upper * upper - lower * lower + length * length) / (2 * length);
    let side = new V(0, -1, -0.32);
    side.addScaledVector(along, -side.dot(along)).normalize();
    const elbow = along
      .clone()
      .multiplyScalar(projection)
      .addScaledVector(
        side,
        Math.sqrt(max(0, upper * upper - projection * projection)),
      );
    function aim(joint, target) {
      const relative = target
        .normalize()
        .applyQuaternion(
          joint.parent.getWorldQuaternion(new T.Quaternion()).invert(),
        );
      joint.quaternion.slerp(
        new T.Quaternion().setFromUnitVectors(new V(0, -1, 0), relative),
        q,
      );
      joint.updateMatrixWorld(true);
    }
    aim(sh, elbow.clone());
    aim(el, along.multiplyScalar(length).sub(elbow));
  }
  if (hero.animal)
    prop.position.copy(hero.group.position).add(new T.Vector3(0.74, 0.28, 0.1));
  else
    prop.position.copy(
      hero.arm.R.el.localToWorld(new T.Vector3(0, -0.32, 0.03)),
    );
  if (boat.visible) {
    boat.position.set(-0.51, 0.05 + 0.054 * s, -0.4);
    boat.rotation.z = 0.084 * s;
    if (plan.cast[0] === "sage") {
      hero.group.position.set(-0.53, 0.22, -0.41);
      hero.group.scale.setScalar(0.61);
    }
  }
  if (plan.prop === "mountain")
    prop.position.set(
      0,
      plan.cast[0] === "kurma" ? hero.group.position.y + 1.07 : 2.25 + q * 0.74,
      0,
    );
  if (plan.prop === "mountain" && plan.cast[0] === "krishna")
    prop.position.y = 2.64 + 0.042 * s;
  if (plan.prop === "ganga") prop.position.set(0.082 * s, 1.95, -0.061);
  if (plan.prop === "poison" && beat === 7)
    prop.position.set(0, 1.21 + 0.55 * q, 0.28);
  if (plan.prop === "bow") {
    prop.rotation.z = 0.31 + 0.66 * q;
    prop.position.y -= 0.18;
  }
  if (plan.prop === "earth") prop.position.set(0, 2.12 + 0.14 * q, 0.24);
  if (plan.prop === "ring" || plan.prop === "lotus") prop.position.z += 0.043;
  if (plan.prop === "vision") prop.position.set(0.28, 1.22, 0.35);
  prop.rotation.y = s * 0.44;
  crack.visible = pillar.visible && ["strike", "reveal"].includes(g);
  crack.scale.y = g === "strike" ? ease((u - 0.56) / 0.32) : 1;
  motes.forEach((m, i) => {
    m.position.set(
      1.65 * S(3.1 * i) + 0.1 * s,
      3.1 - ((t * 0.29 + i * 0.73) % 3.14),
      C(3.4 * i),
    );
    m.rotation.z = t + i;
    if (plan.prop === "fire") {
      m.position.y = 0.21 + 0.11 * S(i + 7 * t);
      m.scale.y = 0.14 + 0.08 * S(11 * t + i);
    }
    if (location === "sea") {
      m.position.y = 0.022 + 0.031 * S(t * 3 + i);
      m.scale.set(0.37, 0.017, 0.084);
      m.rotation.z = 0;
    }
  });
  let close = !boat.visible && !wide && beat % 3 !== 0 && !hero.animal;
  let focus = close ? height * 0.735 : height * 0.57;
  let d = close
    ? height * (1.02 - 0.18 * q)
    : max(two ? 4.27 : 3.15, height * 1.92) - 0.28 * q;
  if (plan.prop === "mountain") {
    focus = 1.63;
    d = 5.94;
  }
  if (boat.visible) {
    focus = 0.77;
    d = 5.85;
  }
  if (plan.prop === "earth") {
    focus = 1.39;
    d = 4.11;
  }
  if (plan.prop === "bow") {
    focus = 1.39;
    d = 4.32;
  }
  if (plan.cast.includes("crocodile")) d = 5.8;
  if (plan.cast.includes("elephant") || plan.cast.includes("matsya"))
    d = max(5.63, d);
  if (plan.cast[0] === "kurma") focus = 1.18;
  const angle = (beat % 2 ? 1 : -1) * (0.28 - 0.46 * q);
  cam.position.set(d * S(angle), focus - 0.21 + 0.11 * s, d * C(angle));
  cam.lookAt(0, focus, 0);
  scene.updateMatrixWorld();
  cam.updateMatrixWorld();
  return g === "strike" ? 0.48 * Math.exp(-((u - 0.56) ** 2) * 245) : 0;
}
const all = [];
scene.traverse((o) => {
  if (o.isMesh && o.visible) all.push(o);
});
let nv = 0,
  ni = 0;
for (let m of all) {
  let g = m.geometry;
  nv += g.attributes.position.count;
  ni += g.index?.count ?? g.attributes.position.count;
}
let vs = new Float32Array(nv * 10),
  ind = new Uint32Array(ni),
  n = 0,
  l = 0;
all.forEach((m, k) => {
  const g = m.geometry,
    { position: p, normal: a, color: c } = g.attributes,
    b = m.material.color;
  for (let j = 0; j < (g.index?.count ?? p.count); j++)
    ind[l++] = n + (g.index ? g.index.array[j] : j);
  for (let i = 0; i < p.count; i++) {
    let j = n++ * 10;
    for (let q = 0; q < 3; q++) {
      vs[j + q] = p.array[i * 3 + q];
      vs[j + 3 + q] = a.array[i * 3 + q];
      vs[j + 6 + q] = c ? c.array[i * 3 + q] : [b.r, b.g, b.b][q];
    }
    vs[j + 9] = k;
  }
});
function send(a) {
  process.stdout.write(Buffer.from(a.buffer));
}
send(new Uint32Array([nv, ni, all.length]));
send(vs);
send(ind);
const clip = new T.Matrix4();
for (let i = 0; i < plan.frames; i++) {
  let buf = new Float32Array(24 + 16 * all.length);
  buf[19] = shot(i / plan.fps);
  clip
    .multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse)
    .toArray(buf);
  cam.position.toArray(buf, 16);
  buf[20] = i / plan.fps;
  all.forEach((m, j) => {
    for (let o = m; o; o = o.parent) if (!o.visible) return;
    m.matrixWorld.toArray(buf, 24 + 16 * j);
  });
  send(buf);
}
