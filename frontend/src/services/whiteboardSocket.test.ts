// @vitest-environment jsdom

import { describe, expect, it, vi } from 'vitest';

import { buildWebSocketUrl, sendClear, sendDraw } from './whiteboardSocket';
import type { DrawElement } from '../types';

describe('buildWebSocketUrl', () => {
  it('собирает адрес комнаты', () => {
    expect(buildWebSocketUrl('abc123', 'ws://localhost:8000')).toBe(
      'ws://localhost:8000/ws/abc123',
    );
  });

  it('убирает завершающий слэш в базовом адресе', () => {
    expect(buildWebSocketUrl('abc123', 'ws://localhost:8000/')).toBe(
      'ws://localhost:8000/ws/abc123',
    );
  });
});

describe('отправка сообщений WebSocket', () => {
  const element: DrawElement = {
    id: 'element-1',
    type: 'line',
    color: '#000000',
    width: 2,
    x1: 1,
    y1: 2,
    x2: 3,
    y2: 4,
  };

  it.each([
    ['CONNECTING', WebSocket.CONNECTING],
    ['CLOSED', WebSocket.CLOSED],
  ])('не отправляет сообщения в состоянии %s', (_state, readyState) => {
    const send = vi.fn();
    const socket = { readyState, send } as unknown as WebSocket;

    expect(() => sendDraw(socket, element)).not.toThrow();
    expect(() => sendClear(socket)).not.toThrow();
    expect(send).not.toHaveBeenCalled();
  });

  it('отправляет сообщения при открытом соединении', () => {
    const send = vi.fn();
    const socket = { readyState: WebSocket.OPEN, send } as unknown as WebSocket;

    sendDraw(socket, element);
    sendClear(socket);

    expect(send).toHaveBeenNthCalledWith(1, JSON.stringify({ type: 'draw', element }));
    expect(send).toHaveBeenNthCalledWith(2, JSON.stringify({ type: 'clear' }));
  });
});
