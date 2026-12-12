// 안드로이드 Chrome용 '탭해서 놓기' AR (WebXR hit-test)
// 바닥에 동그란 표시가 뜨면 화면을 눌러 장비를 놓는다. 크기는 GLB 그대로(1 단위 = 1 m), 다시 맞추지 않는다.
// 바탕: three.js 공식 예제 webxr_ar_hittest (MIT)
import * as THREE from 'three';
import { GLTFLoader } from './vendor/three/addons/loaders/GLTFLoader.js';
import { RoomEnvironment } from './vendor/three/addons/environments/RoomEnvironment.js';

export async function isSupported() {
  try { return !!(navigator.xr && await navigator.xr.isSessionSupported('immersive-ar')); }
  catch (e) { return false; }
}

let built = null;

// 장면 준비 (세션과 무관하게 미리 만들 수 있음)
export async function build(glbUrl) {
  if (built && built.url === glbUrl) return built;
  const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
  renderer.setPixelRatio(window.devicePixelRatio);
  renderer.setSize(window.innerWidth, window.innerHeight);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.NeutralToneMapping;
  renderer.xr.enabled = true;
  renderer.domElement.className = 'xr-canvas';

  const scene = new THREE.Scene();
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.04).texture;
  scene.add(new THREE.HemisphereLight(0xffffff, 0x666666, 0.6));
  const sun = new THREE.DirectionalLight(0xffffff, 1.2);
  sun.position.set(0.5, 2, 1);
  scene.add(sun);

  const camera = new THREE.PerspectiveCamera(70, window.innerWidth / window.innerHeight, 0.01, 30);

  // 장비 (보이지 않게 시작)
  const gltf = await new GLTFLoader().loadAsync(glbUrl);
  const model = gltf.scene;
  const holder = new THREE.Group();
  holder.add(model);
  holder.visible = false;
  scene.add(holder);

  // 바닥 그림자 (부드러운 원형)
  const box = new THREE.Box3().setFromObject(model);
  const size = box.getSize(new THREE.Vector3());
  const cv = document.createElement('canvas'); cv.width = cv.height = 128;
  const g = cv.getContext('2d');
  const grad = g.createRadialGradient(64, 64, 4, 64, 64, 64);
  grad.addColorStop(0, 'rgba(0,0,0,0.45)'); grad.addColorStop(1, 'rgba(0,0,0,0)');
  g.fillStyle = grad; g.fillRect(0, 0, 128, 128);
  const shadow = new THREE.Mesh(
    new THREE.PlaneGeometry(size.x * 1.25, size.z * 1.25),
    new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(cv), transparent: true, depthWrite: false })
  );
  shadow.rotation.x = -Math.PI / 2;
  shadow.position.set((box.min.x + box.max.x) / 2, 0.002, (box.min.z + box.max.z) / 2);
  holder.add(shadow);

  // 바닥 표시 (놓일 자리: 바퀴 범위 크기의 링)
  const r = Math.max(size.x, 0.45) / 2;
  const reticle = new THREE.Mesh(
    new THREE.RingGeometry(r * 0.88, r, 48).rotateX(-Math.PI / 2),
    new THREE.MeshBasicMaterial({ color: 0xC8B27C, transparent: true, opacity: 0.9 })
  );
  const dot = new THREE.Mesh(new THREE.CircleGeometry(0.02, 24).rotateX(-Math.PI / 2), reticle.material);
  reticle.add(dot);
  reticle.matrixAutoUpdate = false;
  reticle.visible = false;
  scene.add(reticle);

  built = { url: glbUrl, renderer, scene, camera, holder, reticle, size };
  return built;
}

// AR 시작. ui: { overlay, status, btnPlace, btnLeft, btnRight, btnClose }
export async function start(glbUrl, ui) {
  const b = await build(glbUrl);
  const { renderer, scene, camera, holder, reticle } = b;
  const session = await navigator.xr.requestSession('immersive-ar', {
    requiredFeatures: ['hit-test'],
    optionalFeatures: ['dom-overlay', 'local-floor'],
    domOverlay: { root: ui.overlay }
  });
  document.body.appendChild(renderer.domElement);
  ui.overlay.classList.add('on');
  renderer.xr.setReferenceSpaceType('local');
  await renderer.xr.setSession(session);

  const viewerSpace = await session.requestReferenceSpace('viewer');
  const hitSource = await session.requestHitTestSource({ space: viewerSpace });

  let placing = true;      // true: 바닥 표시를 따라다니는 중
  let found = false;
  holder.visible = false;
  const say = t => { ui.status.textContent = t; };
  say('휴대폰을 1~2 m 앞 바닥으로 향하고 천천히 좌우로 움직여 주세요.');

  let foundAt = 0;            // 바닥을 처음 찾은 시각 (추적이 안정되기 전 배치를 막아 크기 오차를 줄임)
  const READY_MS = 2500;
  const place = () => {
    if (!reticle.visible) return;
    if (performance.now() - foundAt < READY_MS) { say('바닥을 더 정확히 재는 중이에요. 휴대폰을 천천히 좌우로 조금 더 움직여 주세요.'); return; }
    const p = new THREE.Vector3().setFromMatrixPosition(reticle.matrix);
    holder.position.copy(p);
    // 장비 정면(+Z)이 사용자를 보도록
    const cam = new THREE.Vector3().setFromMatrixPosition(camera.matrixWorld);
    holder.rotation.set(0, Math.atan2(cam.x - p.x, cam.z - p.z), 0);
    holder.visible = true;
    placing = false;
    reticle.visible = false;
    ui.btnPlace.hidden = false;
    ui.btnLeft.hidden = ui.btnRight.hidden = false;
    say('놓았어요. 옮기려면 "다시 놓기", 방향은 ⟲ ⟳ 버튼으로 돌려요.');
  };

  // 화면 탭 (오버레이 버튼 위의 탭은 제외)
  const noSelect = e => e.preventDefault();
  ui.overlay.querySelectorAll('button').forEach(el => el.addEventListener('beforexrselect', noSelect));
  const onSelect = () => { if (placing) place(); };
  session.addEventListener('select', onSelect);

  const onPlace = () => {
    placing = true; holder.visible = false;
    ui.btnPlace.hidden = true; ui.btnLeft.hidden = ui.btnRight.hidden = true;
    say(found ? '금색 동그라미가 놓고 싶은 자리에 오면 화면을 눌러 주세요.' : '바닥을 찾는 중이에요. 천천히 움직여 주세요.');
  };
  const turn = deg => () => { holder.rotation.y += THREE.MathUtils.degToRad(deg); };
  const onLeft = turn(15), onRight = turn(-15);
  const onClose = () => session.end();
  ui.btnPlace.addEventListener('click', onPlace);
  ui.btnLeft.addEventListener('click', onLeft);
  ui.btnRight.addEventListener('click', onRight);
  ui.btnClose.addEventListener('click', onClose);
  ui.btnPlace.hidden = true; ui.btnLeft.hidden = ui.btnRight.hidden = true;

  let lostFrames = 0, readySaid = false;
  renderer.setAnimationLoop((t, frame) => {
    if (frame && placing) {
      const hits = frame.getHitTestResults(hitSource);
      const ref = renderer.xr.getReferenceSpace();
      if (hits.length) {
        const pose = hits[0].getPose(ref);
        reticle.matrix.fromArray(pose.transform.matrix);
        reticle.visible = true;
        lostFrames = 0;
        if (!found) { found = true; foundAt = performance.now(); say('바닥을 재는 중이에요. 천천히 좌우로 조금 더 움직여 주세요.'); }
        else if (foundAt && performance.now() - foundAt > READY_MS && !readySaid) { readySaid = true; say('준비됐어요. 금색 동그라미를 놓고 싶은 자리에 맞추고 화면을 눌러 주세요.'); }
      } else if (++lostFrames > 30) {
        reticle.visible = false;
      }
    }
    renderer.render(scene, camera);
  });

  return new Promise(resolve => {
    session.addEventListener('end', () => {
      renderer.setAnimationLoop(null);
      hitSource.cancel && hitSource.cancel();
      session.removeEventListener('select', onSelect);
      ui.btnPlace.removeEventListener('click', onPlace);
      ui.btnLeft.removeEventListener('click', onLeft);
      ui.btnRight.removeEventListener('click', onRight);
      ui.btnClose.removeEventListener('click', onClose);
      ui.overlay.classList.remove('on');
      renderer.domElement.remove();
      holder.visible = false; reticle.visible = false;
      resolve();
    }, { once: true });
  });
}
