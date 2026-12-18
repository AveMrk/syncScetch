import type { DrawElement, Participant, RoomSnapshot, ServerMessage } from '../types';

/** Разбирает JSON кадра сервера и отбрасывает неизвестные/неполные сообщения. */
export function parseServerMessage(raw: string): ServerMessage | null {
  let value: unknown;
  try {
    value = JSON.parse(raw);
  } catch {
    return null;
  }
  if (!isRecord(value) || typeof value.type !== 'string') return null;

  switch (value.type) {
    case 'init':
      return isRoomSnapshot(value.room) && isParticipant(value.you)
        ? (value as unknown as Extract<ServerMessage, { type: 'init' }>)
        : null;
    case 'draw':
      return isDrawElement(value.element) && typeof value.from === 'string'
        ? (value as unknown as Extract<ServerMessage, { type: 'draw' }>)
        : null;
    case 'clear':
      return typeof value.from === 'string'
        ? (value as Extract<ServerMessage, { type: 'clear' }>)
        : null;
    case 'join':
      return (value.user === null || isParticipant(value.user)) && isParticipants(value.users)
        ? (value as unknown as Extract<ServerMessage, { type: 'join' }>)
        : null;
    case 'leave':
      return typeof value.user_id === 'string' && isParticipants(value.users)
        ? (value as unknown as Extract<ServerMessage, { type: 'leave' }>)
        : null;
    case 'pong':
      return { type: 'pong' };
    case 'error':
      return typeof value.message === 'string' ? { type: 'error', message: value.message } : null;
    default:
      return null;
  }
}

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === 'object' && value !== null && !Array.isArray(value);
}

function isParticipant(value: unknown): value is Participant {
  return (
    isRecord(value) &&
    typeof value.user_id === 'string' &&
    typeof value.name === 'string' &&
    typeof value.color === 'string'
  );
}

function isParticipants(value: unknown): value is Participant[] {
  return Array.isArray(value) && value.every(isParticipant);
}

function isDrawElement(value: unknown): value is DrawElement {
  return (
    isRecord(value) &&
    typeof value.id === 'string' &&
    typeof value.type === 'string' &&
    typeof value.color === 'string' &&
    typeof value.width === 'number'
  );
}

function isRoomSnapshot(value: unknown): value is RoomSnapshot {
  return (
    isRecord(value) &&
    typeof value.id === 'string' &&
    typeof value.name === 'string' &&
    Array.isArray(value.elements) &&
    value.elements.every(isDrawElement) &&
    isParticipants(value.users)
  );
}

export interface WhiteboardState {
  elements: DrawElement[];
  participants: Participant[];
  error: string | null;
}

export const initialWhiteboardState: WhiteboardState = {
  elements: [],
  participants: [],
  error: null,
};

export type WhiteboardAction =
  | { type: 'server_message'; message: ServerMessage }
  | { type: 'reset' }
  | { type: 'error'; message: string };

/** Применяет серверные события к состоянию доски и списка участников. */
export function whiteboardReducer(
  state: WhiteboardState,
  action: WhiteboardAction,
): WhiteboardState {
  if (action.type === 'reset') return initialWhiteboardState;
  if (action.type === 'error') return { ...state, error: action.message };

  const { message } = action;
  switch (message.type) {
    case 'init':
      return {
        ...state,
        elements: message.room.elements ?? [],
        participants: message.room.users ?? [],
      };
    case 'draw':
      return state.elements.some((element) => element.id === message.element.id)
        ? state
        : { ...state, elements: [...state.elements, message.element] };
    case 'clear':
      return { ...state, elements: [] };
    case 'join':
    case 'leave':
      return { ...state, participants: message.users ?? [] };
    case 'error':
      return { ...state, error: message.message };
    default:
      return state;
  }
}
