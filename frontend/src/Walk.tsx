import { Canvas, useThree, useFrame } from '@react-three/fiber';
import { Environment, Grid, Html } from '@react-three/drei';
import { useEffect, useMemo, useRef, useState } from 'react';
import * as THREE from 'three';
import { Alternative, FloorPlan, Room, Opening } from './types';

type ViewMode = 'walk' | 'top' | 'front';

const ROOM_COLORS: Record<string, string> = {
  living: '#E8B86D',
  bedroom: '#A9B7D0',
  kitchen: '#E9A47B',
  dining: '#D9B8A5',
  bathroom: '#83B8C4',
  utility: '#A6B99B',
  balcony: '#91BDA5',
  staircase: '#C29B73',
  stair: '#C29B73',
  corridor: '#C8C2B5',
  storage: '#B7A8C9',
  default: '#D5D1C7',
};

function getRoomType(room: Room) {
  return `${room.room_type || ''} ${room.name || ''}`.toLowerCase();
}

function getRoomColor(room: Room) {
  const type = getRoomType(room);

  for (const [key, color] of Object.entries(ROOM_COLORS)) {
    if (type.includes(key)) return color;
  }

  return room.color || ROOM_COLORS.default;
}

function isStaircase(room: Room) {
  const type = getRoomType(room);
  return type.includes('stair');
}

function isDoor(opening: Opening) {
  return opening.kind === 'door';
}

/**
 * Room floor slabs, perimeter walls and internal room labels.
 */
function RoomScene({ p }: { p: FloorPlan }) {
  return (
    <group>
      {p.rooms.map((room) => {
        const color = getRoomColor(room);
        const cx = room.x + room.width / 2;
        const cz = room.z + room.depth / 2;
        const wallHeight = room.height || 9;

        return (
          <group key={room.id}>
            {/* Room floor */}
            <mesh
              position={[cx, 0, cz]}
              receiveShadow
            >
              <boxGeometry args={[room.width, 0.12, room.depth]} />
              <meshStandardMaterial
                color={color}
                roughness={0.88}
              />
            </mesh>

            {/* Perimeter walls */}
            {[
              {
                x: cx,
                z: room.z,
                w: room.width,
                d: 0.22,
              },
              {
                x: cx,
                z: room.z + room.depth,
                w: room.width,
                d: 0.22,
              },
              {
                x: room.x,
                z: cz,
                w: 0.22,
                d: room.depth,
              },
              {
                x: room.x + room.width,
                z: cz,
                w: 0.22,
                d: room.depth,
              },
            ].map((wall, index) => (
              <mesh
                key={index}
                position={[wall.x, wallHeight / 2, wall.z]}
                castShadow
                receiveShadow
              >
                <boxGeometry
                  args={[wall.w, wallHeight, wall.d]}
                />
                <meshStandardMaterial
                  color="#F1EDE3"
                  roughness={0.8}
                />
              </mesh>
            ))}

            {/* Room identification */}
            <Html
              position={[cx, 0.5, cz]}
              center
              distanceFactor={18}
              style={{ pointerEvents: 'none' }}
            >
              <div className="room-tag">
                {room.name}
                <small>
                  {Math.round(
                    room.area_sqft ||
                      room.width * room.depth
                  )}{' '}
                  sq ft
                </small>
              </div>
            </Html>
          </group>
        );
      })}
    </group>
  );
}

/**
 * Draws the actual openings returned by the backend.
 * Coordinates are interpreted as the opening's position along its wall.
 */
function OpeningScene({ p }: { p: FloorPlan }) {
  const openings = p.openings || [];

  return (
    <group>
      {openings.map((opening) => {
        const room = p.rooms.find(
          (item) => item.id === opening.room_id
        );

        if (!room) return null;

        const door = isDoor(opening);
        const width = Math.max(0.8, opening.width);

        let position: [number, number, number];
        let rotation = 0;

        switch (opening.wall) {
          case 'north':
            position = [
              opening.x + width / 2,
              door ? 1.1 : 2.5,
              room.z,
            ];
            break;

          case 'south':
            position = [
              opening.x + width / 2,
              door ? 1.1 : 2.5,
              room.z + room.depth,
            ];
            break;

          case 'east':
            position = [
              room.x + room.width,
              door ? 1.1 : 2.5,
              opening.z + width / 2,
            ];
            rotation = Math.PI / 2;
            break;

          default:
            position = [
              room.x,
              door ? 1.1 : 2.5,
              opening.z + width / 2,
            ];
            rotation = Math.PI / 2;
        }

        return (
          <group
            key={opening.id}
            position={position}
            rotation={[0, rotation, 0]}
          >
            {door ? (
              <>
                {/* Door frame */}
                <mesh position={[0, 0.05, 0]}>
                  <boxGeometry args={[width + 0.15, 2.3, 0.12]} />
                  <meshStandardMaterial color="#795438" />
                </mesh>

                {/* Door panel */}
                <mesh position={[0, 0.05, 0.09]}>
                  <boxGeometry args={[width - 0.12, 2.15, 0.08]} />
                  <meshStandardMaterial color="#A87549" />
                </mesh>

                {/* Handle */}
                <mesh
                  position={[
                    width * 0.3,
                    0.05,
                    0.16,
                  ]}
                >
                  <sphereGeometry args={[0.055, 12, 12]} />
                  <meshStandardMaterial
                    color="#D6BA82"
                    metalness={0.7}
                  />
                </mesh>
              </>
            ) : (
              <>
                {/* Window frame */}
                <mesh>
                  <boxGeometry args={[width, 1.2, 0.12]} />
                  <meshStandardMaterial color="#477B83" />
                </mesh>

                {/* Glass */}
                <mesh position={[0, 0, 0.08]}>
                  <boxGeometry args={[width - 0.12, 1.05, 0.04]} />
                  <meshPhysicalMaterial
                    color="#A9DDE5"
                    transparent
                    opacity={0.72}
                    roughness={0.15}
                    metalness={0.1}
                  />
                </mesh>

                {/* Window divider */}
                <mesh position={[0, 0, 0.12]}>
                  <boxGeometry args={[0.045, 1.08, 0.04]} />
                  <meshStandardMaterial color="#477B83" />
                </mesh>
              </>
            )}
          </group>
        );
      })}
    </group>
  );
}

/**
 * Schematic staircase with visible treads and landing.
 * This is a visual representation, not a structural stair design.
 */
function StaircaseScene({ room }: { room: Room }) {
  const steps = 10;
  const stepWidth = Math.max(1.2, room.width * 0.72);
  const stepDepth = Math.max(0.45, room.depth * 0.075);
  const stepRise = 0.28;

  const startX = room.x + (room.width - stepWidth) / 2;
  const startZ = room.z + 0.4;

  return (
    <group>
      {Array.from({ length: steps }).map((_, index) => (
        <mesh
          key={index}
          position={[
            startX + stepWidth / 2,
            0.15 + index * stepRise,
            startZ + index * stepDepth,
          ]}
          castShadow
        >
          <boxGeometry
            args={[
              stepWidth,
              0.3 + index * 0.015,
              stepDepth,
            ]}
          />
          <meshStandardMaterial
            color={index % 2 === 0 ? '#B88759' : '#D5B18B'}
            roughness={0.82}
          />
        </mesh>
      ))}

      {/* Upper landing */}
      <mesh
        position={[
          startX + stepWidth / 2,
          steps * stepRise + 0.15,
          startZ + steps * stepDepth + 0.5,
        ]}
      >
        <boxGeometry
          args={[stepWidth, 0.3, 1.2]}
        />
        <meshStandardMaterial color="#B88759" />
      </mesh>

      {/* Side railings */}
      {[-1, 1].map((side) => (
        <group key={side}>
          <mesh
            position={[
              startX + stepWidth / 2 + side * (stepWidth / 2),
              1.1,
              startZ + (steps * stepDepth) / 2,
            ]}
          >
            <boxGeometry
              args={[0.07, 1.7, steps * stepDepth]}
            />
            <meshStandardMaterial color="#594B3C" />
          </mesh>
        </group>
      ))}

      <Html
        position={[
          startX + stepWidth / 2,
          3.8,
          startZ + steps * stepDepth,
        ]}
        center
        style={{ pointerEvents: 'none' }}
      >
        <div className="room-tag stair-label">
          UP ↑
          <small>Staircase</small>
        </div>
      </Html>
    </group>
  );
}

function Scene({ p }: { p: FloorPlan }) {
  const stairs = p.rooms.filter(isStaircase);

  return (
    <group>
      {/* Base slab */}
      <mesh
        position={[p.width / 2, -0.16, p.depth / 2]}
        receiveShadow
      >
        <boxGeometry args={[p.width + 0.8, 0.2, p.depth + 0.8]} />
        <meshStandardMaterial color="#B9B4A9" />
      </mesh>

      <RoomScene p={p} />
      <OpeningScene p={p} />

      {stairs.map((room) => (
        <StaircaseScene key={room.id} room={room} />
      ))}

      <Grid
        position={[p.width / 2, -0.04, p.depth / 2]}
        args={[p.width, p.depth]}
        cellSize={2}
        sectionSize={10}
        fadeDistance={80}
      />
    </group>
  );
}

/**
 * First-person camera.
 * Scroll moves forward/backward; WASD also moves the camera.
 */
function Camera({
  p,
  view,
}: {
  p: FloorPlan;
  view: ViewMode;
}) {
  const { camera, gl } = useThree();

  const keys = useRef<Record<string, boolean>>({});
  const wheel = useRef(0);
  const yaw = useRef(Math.PI);
  const pitch = useRef(0);

  const position = useRef(
    new THREE.Vector3(p.width / 2, 1.7, p.depth / 2)
  );

  useEffect(() => {
    const keyDown = (event: KeyboardEvent) => {
      keys.current[event.key.toLowerCase()] = true;
    };

    const keyUp = (event: KeyboardEvent) => {
      keys.current[event.key.toLowerCase()] = false;
    };

    const wheelHandler = (event: WheelEvent) => {
      if (view === 'walk') {
        event.preventDefault();
        wheel.current += event.deltaY > 0 ? 1 : -1;
      }
    };

    const mouseMove = (event: MouseEvent) => {
      if (
        view === 'walk' &&
        document.pointerLockElement === gl.domElement
      ) {
        yaw.current -= event.movementX * 0.002;
        pitch.current = THREE.MathUtils.clamp(
          pitch.current - event.movementY * 0.002,
          -0.9,
          0.9
        );
      }
    };

    const clickHandler = () => {
      if (view === 'walk') {
        gl.domElement.requestPointerLock?.();
      }
    };

    gl.domElement.addEventListener('wheel', wheelHandler, {
      passive: false,
    });

    gl.domElement.addEventListener('click', clickHandler);

    window.addEventListener('keydown', keyDown);
    window.addEventListener('keyup', keyUp);
    window.addEventListener('mousemove', mouseMove);

    return () => {
      gl.domElement.removeEventListener('wheel', wheelHandler);
      gl.domElement.removeEventListener('click', clickHandler);

      window.removeEventListener('keydown', keyDown);
      window.removeEventListener('keyup', keyUp);
      window.removeEventListener('mousemove', mouseMove);
    };
  }, [gl, view]);

  useEffect(() => {
    if (view === 'top') {
      camera.position.set(
        p.width / 2,
        Math.max(p.width, p.depth) * 1.25,
        p.depth / 2
      );

      camera.up.set(0, 0, -1);
      camera.lookAt(p.width / 2, 0, p.depth / 2);
    } else if (view === 'front') {
      camera.position.set(
        p.width / 2,
        Math.max(p.width, p.depth) * 0.85,
        p.depth * 1.6
      );

      camera.up.set(0, 1, 0);
      camera.lookAt(p.width / 2, 1, p.depth / 2);
    } else {
      position.current.set(
        p.width / 2,
        1.7,
        p.depth / 2
      );

      yaw.current = Math.PI;
      pitch.current = 0;

      camera.up.set(0, 1, 0);
      camera.position.copy(position.current);
      camera.rotation.order = 'YXZ';
      camera.rotation.set(0, Math.PI, 0);
    }
  }, [view, p, camera]);

  useFrame((_, delta) => {
    if (view !== 'walk') return;

    const forward =
      wheel.current +
      (keys.current.w || keys.current.arrowup ? 1 : 0) -
      (keys.current.s || keys.current.arrowdown ? 1 : 0);

    const side =
      (keys.current.d ? 1 : 0) -
      (keys.current.a ? 1 : 0);

    if (forward || side) {
      const forwardVector = new THREE.Vector3(
        -Math.sin(yaw.current),
        0,
        -Math.cos(yaw.current)
      );

      const rightVector = new THREE.Vector3(
        Math.cos(yaw.current),
        0,
        -Math.sin(yaw.current)
      );

      const movement = Math.min(delta * 5, 0.35);

      position.current.addScaledVector(
        forwardVector,
        Math.sign(forward) * Math.min(Math.abs(forward), 1) * movement
      );

      position.current.addScaledVector(
        rightVector,
        side * movement
      );

      // Keep the camera within the building footprint.
      position.current.x = THREE.MathUtils.clamp(
        position.current.x,
        0.7,
        p.width - 0.7
      );

      position.current.z = THREE.MathUtils.clamp(
        position.current.z,
        0.7,
        p.depth - 0.7
      );
    }

    wheel.current = 0;

    camera.position.copy(position.current);
    camera.rotation.order = 'YXZ';
    camera.rotation.set(pitch.current, yaw.current, 0);
  });

  return null;
}

export default function Walk({
  a,
  floor,
}: {
  a: Alternative;
  floor: number;
}) {
  const p =
    a.floors.find((item) => item.floor === floor) ||
    a.floors[0];

  const [view, setView] = useState<ViewMode>('walk');

  if (!p) {
    return <div className="walk-empty">No floor data available.</div>;
  }

  return (
    <div className="walk">
      <Canvas
        shadows
        camera={{
          position: [p.width / 2, 1.7, p.depth / 2],
          fov: 72,
        }}
      >
        <color attach="background" args={['#DCE7E2']} />

        <ambientLight intensity={1.15} />

        <directionalLight
          position={[25, 35, 20]}
          intensity={2}
          castShadow
        />

        <Environment preset="city" />

        <Scene p={p} />

        <Camera p={p} view={view} />
      </Canvas>

      <div className="view-toolbar">
        <button
          className={view === 'walk' ? 'selected' : ''}
          onClick={() => setView('walk')}
        >
          Walkthrough
        </button>

        <button
          className={view === 'top' ? 'selected' : ''}
          onClick={() => setView('top')}
        >
          Top view
        </button>

        <button
          className={view === 'front' ? 'selected' : ''}
          onClick={() => setView('front')}
        >
          Front view
        </button>
      </div>

      <div className="hud">
        {view === 'walk'
          ? 'FIRST-PERSON WALKTHROUGH'
          : view === 'top'
            ? 'BIRD’S-EYE FLOOR VIEW'
            : 'FRONT ELEVATION VIEW'}

        <small>
          {view === 'walk'
            ? 'Scroll to move · Click the scene and move your mouse to look · WASD to move'
            : 'Explore the room layout and labelled spaces.'}
        </small>
      </div>

      <div className="scene-legend">
        <b>SPACE LEGEND</b>

        {p.rooms.map((room) => (
          <span key={room.id}>
            <i style={{ background: getRoomColor(room) }} />
            {room.name}
          </span>
        ))}

        <span>
          <i style={{ background: '#A87549' }} />
          Doors
        </span>

        <span>
          <i style={{ background: '#A9DDE5' }} />
          Windows
        </span>
      </div>
    </div>
  );
}