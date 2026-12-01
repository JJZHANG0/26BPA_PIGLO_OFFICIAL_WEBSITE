import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";

const directions = {
  cleaner: [-0.58, 0.45, 1],
  brush: [0, 0.12, 1],
  palette: [-0.36, 0.99, 1],
  board: [-0.47, 0.62, 1],
};

export async function createViewer(host, id) {
  const gltf = await new GLTFLoader().loadAsync(`./models/${id}.glb`);
  const object = gltf.scene;
  const render = new THREE.WebGLRenderer({
    antialias: true,
    alpha: false,
    powerPreference: "high-performance",
  });
  render.setPixelRatio(Math.min(window.devicePixelRatio, 1.7));
  render.setClearColor(0xf0efe9);
  render.outputColorSpace = THREE.SRGBColorSpace;
  render.toneMapping = THREE.ACESFilmicToneMapping;
  render.toneMappingExposure = 0.96;
  host.appendChild(render.domElement);
  render.domElement.tabIndex = 0;
  render.domElement.setAttribute(
    "aria-label",
    document.documentElement.lang === "en"
      ? "Rotate with the arrow keys; use plus and minus to zoom."
      : "方向键旋转，加减键缩放。",
  );
  const scene = new THREE.Scene(),
    camera = new THREE.PerspectiveCamera(29, 1, 0.01, 130);
  const gen = new THREE.PMREMGenerator(render),
    room = new RoomEnvironment(),
    environment = gen.fromScene(room, 0.025);
  room.dispose();
  gen.dispose();
  scene.environment = environment.texture;
  scene.environmentIntensity = 0.82;
  const key = new THREE.DirectionalLight(0xfff4e0, 1.52);
  key.position.set(-4, 6, 3);
  const rim = new THREE.DirectionalLight(0xe5edfc, 0.8);
  rim.position.set(4, 4, -5);
  scene.add(key, rim, new THREE.HemisphereLight(0xfff9ec, 0x928e81, 0.48));
  const pivot = new THREE.Group();
  scene.add(pivot);
  pivot.add(object);
  if (id === "brush") object.rotation.z -= 1.05;
  if (id === "cleaner")
    object.traverse((mesh) => {
      if (!mesh.isMesh) return;
      const m = mesh.material;
      if (m.name === "PC_Window") {
        m.transparent = true;
        m.opacity = 0.32;
        m.thickness = 0.055;
        m.depthWrite = false;
      }
      if (
        m.name.startsWith("WATER_") ||
        ["PP_Reservoir", "PP_Collector"].includes(m.name)
      ) {
        m.transmission = 0;
        m.transparent = true;
        m.depthWrite = false;
        m.opacity = m.name.startsWith("WATER_") ? 0.39 : 0.22;
        mesh.renderOrder = m.name.startsWith("WATER_") ? 2 : 3;
      }
    });
  object.updateWorldMatrix(true, true);
  const box = new THREE.Box3().setFromObject(object, true),
    center = box.getCenter(new THREE.Vector3());
  const size = box.getSize(new THREE.Vector3());
  const scale = 4.3 / Math.max(size.x, size.y, size.z);
  object.position.sub(center);
  pivot.scale.setScalar(scale);
  const extents = size.multiplyScalar(scale * 0.5);
  const c = new OrbitControls(camera, render.domElement);
  c.enablePan = false;
  c.enableDamping = true;
  c.dampingFactor = 0.15;
  c.minDistance = 1.25;
  c.maxDistance = 22;
  c.minPolarAngle = 0.005;
  c.maxPolarAngle = Math.PI * 0.95;
  let dirty = true,
    disposed = false;
  c.addEventListener("change", () => (dirty = true));
  function reset() {
    const dir = new THREE.Vector3(...directions[id]).normalize(),
      right = new THREE.Vector3().crossVectors(camera.up, dir).normalize(),
      up = new THREE.Vector3().crossVectors(dir, right);
    const tangent = Math.tan(THREE.MathUtils.degToRad(camera.fov / 2));
    let distance = 0;
    for (const x of [-extents.x, extents.x])
      for (const y of [-extents.y, extents.y])
        for (const z of [-extents.z, extents.z]) {
          const point = new THREE.Vector3(x, y, z);
          distance = Math.max(
            distance,
            point.dot(dir) +
              Math.max(
                Math.abs(point.dot(right)) / (tangent * camera.aspect),
                Math.abs(point.dot(up)) / tangent,
              ) *
                1.2,
          );
        }
    c.target.set(0, 0, 0);
    camera.position.copy(dir).multiplyScalar(distance);
    c.update();
    dirty = true;
  }
  function resize() {
    const { width, height } = host.getBoundingClientRect();
    if (!width || !height) return;
    render.setSize(width, height, false);
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    reset();
  }
  const observer = new ResizeObserver(resize);
  observer.observe(host);
  resize();
  render.domElement.addEventListener("keydown", (e) => {
    if (
      ![
        "ArrowUp",
        "ArrowDown",
        "ArrowRight",
        "ArrowLeft",
        "+",
        "=",
        "-",
      ].includes(e.key)
    )
      return;
    e.preventDefault();
    const s = new THREE.Spherical().setFromVector3(
      camera.position.clone().sub(c.target),
    );
    if (e.key === "ArrowUp") s.phi -= 0.14;
    if (e.key === "ArrowDown") s.phi += 0.14;
    if (e.key === "ArrowLeft") s.theta -= 0.15;
    if (e.key === "ArrowRight") s.theta += 0.15;
    if (e.key === "-" || e.key === "+" || e.key === "=")
      s.radius *= e.key === "-" ? 1.15 : 0.87;
    s.phi = THREE.MathUtils.clamp(s.phi, c.minPolarAngle, c.maxPolarAngle);
    s.radius = THREE.MathUtils.clamp(s.radius, c.minDistance, c.maxDistance);
    camera.position.setFromSpherical(s).add(c.target);
    c.update();
    dirty = true;
  });
  render.setAnimationLoop(() => {
    if (disposed || document.hidden) return;
    c.update();
    if (dirty) {
      render.render(scene, camera);
      dirty = false;
    }
  });
  return {
    reset,
    dispose() {
      if (disposed) return;
      disposed = true;
      render.setAnimationLoop(null);
      observer.disconnect();
      c.dispose();
      const geometries = new Set(),
        materials = new Set(),
        textures = new Set();
      object.traverse((o) => {
        if (!o.isMesh) return;
        geometries.add(o.geometry);
        for (const m of [].concat(o.material)) {
          materials.add(m);
          for (const prop of Object.values(m))
            if (prop?.isTexture) textures.add(prop);
        }
      });
      for (const asset of [...geometries, ...materials, ...textures])
        asset.dispose();
      environment.dispose();
      render.dispose();
      render.forceContextLoss();
      render.domElement.remove();
    },
  };
}
