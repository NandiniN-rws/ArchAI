import { FloorPlan, Room } from './types';

const COLORS: Record<string, string> = {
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
  default: '#D5D1C7',
};

function colorFor(room: Room) {
  const type = `${room.room_type || ''} ${room.name}`.toLowerCase();

  for (const [key, color] of Object.entries(COLORS)) {
    if (type.includes(key)) return color;
  }

  return room.color || COLORS.default;
}

export default function Plan({ p }: { p: FloorPlan }) {
  const scale = Math.min(
    560 / p.width,
    390 / p.depth
  );

  const offset = 30;

  return (
    <div className="plan-container">
      <svg
        viewBox={`0 0 ${p.width * scale + offset * 2} ${
          p.depth * scale + offset * 2
        }`}
        className="plan"
        role="img"
        aria-label={`Floor ${p.floor + 1} floor plan`}
      >
        {/* Site boundary */}
        <rect
          x={offset}
          y={offset}
          width={p.width * scale}
          height={p.depth * scale}
          fill="#F7F5EF"
          stroke="#35483A"
          strokeWidth="3"
        />

        {/* Rooms */}
        {p.rooms.map((room) => {
          const x = offset + room.x * scale;
          const y = offset + room.z * scale;
          const width = room.width * scale;
          const height = room.depth * scale;

          return (
            <g key={room.id}>
              <rect
                x={x}
                y={y}
                width={width}
                height={height}
                fill={colorFor(room)}
                stroke="#5B6258"
                strokeWidth="1.5"
              />

              <text
                x={x + width / 2}
                y={y + height / 2 - 5}
                textAnchor="middle"
                dominantBaseline="middle"
                className="plan-room-label"
              >
                {room.name}
              </text>

              <text
                x={x + width / 2}
                y={y + height / 2 + 12}
                textAnchor="middle"
                className="plan-room-area"
              >
                {Math.round(
                  room.area_sqft || room.width * room.depth
                )}{' '}
                sq ft
              </text>

              {/* Stair treads in the plan */}
              {`${room.room_type || ''} ${room.name}`
                .toLowerCase()
                .includes('stair') &&
                Array.from({ length: 7 }).map((_, index) => (
                  <line
                    key={index}
                    x1={x + width * 0.2}
                    x2={x + width * 0.8}
                    y1={y + height * (0.2 + index * 0.09)}
                    y2={y + height * (0.2 + index * 0.09)}
                    stroke="#795438"
                    strokeWidth="2"
                  />
                ))}

              {`${room.room_type || ''} ${room.name}`
                .toLowerCase()
                .includes('stair') && (
                <text
                  x={x + width / 2}
                  y={y + height * 0.88}
                  textAnchor="middle"
                  className="plan-room-area"
                >
                  UP ↑
                </text>
              )}
            </g>
          );
        })}

        {/* Doors and windows */}
        {(p.openings || []).map((opening) => {
          const room = p.rooms.find(
            (item) => item.id === opening.room_id
          );

          if (!room) return null;

          const isDoor = opening.kind === 'door';
          const openingWidth = Math.max(
            opening.width * scale,
            5
          );

          let x = offset + opening.x * scale;
          let y = offset + opening.z * scale;
          let rotation = 0;

          if (
            opening.wall === 'north' ||
            opening.wall === 'south'
          ) {
            y =
              offset +
              (opening.wall === 'north'
                ? room.z
                : room.z + room.depth) *
                scale;
          } else {
            x =
              offset +
              (opening.wall === 'west'
                ? room.x
                : room.x + room.width) *
                scale;

            rotation = 90;
          }

          return (
            <g
              key={opening.id}
              transform={`translate(${x},${y}) rotate(${rotation})`}
            >
              <line
                x1={0}
                y1={0}
                x2={openingWidth}
                y2={0}
                stroke="#F7F5EF"
                strokeWidth="5"
              />

              <line
                x1={0}
                y1={0}
                x2={openingWidth}
                y2={0}
                stroke={isDoor ? '#8A5834' : '#318D9B'}
                strokeWidth="3"
              />
            </g>
          );
        })}
      </svg>

      <div className="plan-key">
        <span>
          <i className="door-key" />
          Door
        </span>

        <span>
          <i className="window-key" />
          Window
        </span>

        <span>
          Stair treads shown schematically
        </span>
      </div>
    </div>
  );
}