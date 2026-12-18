// @vitest-environment jsdom

import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, describe, expect, it, vi } from 'vitest';

import { useWhiteboard } from './useWhiteboard';
import type { DrawElement } from '../types';

Object.assign(globalThis, { IS_REACT_ACT_ENVIRONMENT: true });

class MockWebSocket {
  static CONNECTING = 0;
  static OPEN = 1;
  static CLOSING = 2;
  static CLOSED = 3;
  static latest: MockWebSocket;

  readyState = MockWebSocket.CONNECTING;
  onopen: ((event: Event) => void) | null = null;
  onmessage: ((event: MessageEvent<string>) => void) | null = null;
  onclose: ((event: CloseEvent) => void) | null = null;
  onerror: ((event: Event) => void) | null = null;
  send = vi.fn();
  close = vi.fn();

  constructor(_url: string) {
    MockWebSocket.latest = this;
  }
}

const firstElement: DrawElement = {
  id: 'first',
  type: 'line',
  color: '#000000',
  width: 2,
  x1: 0,
  y1: 0,
  x2: 10,
  y2: 10,
};

const secondElement: DrawElement = { ...firstElement, id: 'second' };

describe('useWhiteboard', () => {
  afterEach(() => {
    vi.unstubAllGlobals();
    sessionStorage.clear();
  });

  it('оставляет локальное рисование доступным при CONNECTING и offline', () => {
    vi.stubGlobal('WebSocket', MockWebSocket);
    let result: ReturnType<typeof useWhiteboard> | undefined;
    const container = document.createElement('div');
    const root = createRoot(container);
    function Harness() {
      result = useWhiteboard('room-a');
      return null;
    }

    act(() => root.render(<Harness />));
    const socket = MockWebSocket.latest;
    expect(result?.status).toBe('connecting');

    act(() => result?.addElement(firstElement));
    expect(result?.elements).toEqual([firstElement]);
    expect(socket.send).not.toHaveBeenCalled();

    act(() => {
      socket.readyState = MockWebSocket.CLOSED;
      socket.onclose?.(new CloseEvent('close'));
    });
    expect(result?.status).toBe('offline');

    act(() => result?.addElement(secondElement));
    expect(result?.elements).toEqual([firstElement, secondElement]);
    expect(socket.send).not.toHaveBeenCalled();

    act(() => result?.clearBoard());
    expect(result?.elements).toEqual([]);
    expect(socket.send).not.toHaveBeenCalled();

    act(() => root.unmount());
  });

  it('переходит из CONNECTING в online после открытия сокета', () => {
    vi.stubGlobal('WebSocket', MockWebSocket);
    let result: ReturnType<typeof useWhiteboard> | undefined;
    const root = createRoot(document.createElement('div'));
    function Harness() {
      result = useWhiteboard('room-a');
      return null;
    }

    act(() => root.render(<Harness />));
    const socket = MockWebSocket.latest;
    act(() => {
      socket.readyState = MockWebSocket.OPEN;
      socket.onopen?.(new Event('open'));
    });

    expect(result?.status).toBe('online');
    act(() => root.unmount());
  });
});
