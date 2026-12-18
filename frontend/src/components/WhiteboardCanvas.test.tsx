// @vitest-environment jsdom

import { act } from 'react';
import { createRoot } from 'react-dom/client';
import { afterEach, describe, expect, it, vi } from 'vitest';

import WhiteboardCanvas from './WhiteboardCanvas';
import type { DrawElement } from '../types';

Object.assign(globalThis, { IS_REACT_ACT_ENVIRONMENT: true });

const { renderAll } = vi.hoisted(() => ({ renderAll: vi.fn() }));

vi.mock('../services/canvasRenderer', () => ({
  drawElement: vi.fn(),
  renderAll,
}));

const element: DrawElement = {
  id: 'existing',
  type: 'line',
  color: '#000000',
  width: 2,
  x1: 0,
  y1: 0,
  x2: 10,
  y2: 10,
};

describe('WhiteboardCanvas', () => {
  afterEach(() => {
    renderAll.mockClear();
  });

  it('подгоняет размер холста под контейнер при монтировании и resize', () => {
    const container = document.createElement('div');
    Object.defineProperty(container, 'clientWidth', { configurable: true, value: 320 });
    Object.defineProperty(container, 'clientHeight', { configurable: true, value: 240 });
    const root = createRoot(container);

    act(() =>
      root.render(
        <WhiteboardCanvas
          elements={[element]}
          tool="line"
          color="#000000"
          width={2}
          onAddElement={vi.fn()}
        />,
      ),
    );

    const canvas = container.querySelector('canvas');
    expect(canvas?.width).toBe(320);
    expect(canvas?.height).toBe(240);
    expect(renderAll).toHaveBeenLastCalledWith(canvas, [element]);

    Object.defineProperty(container, 'clientWidth', { configurable: true, value: 640 });
    Object.defineProperty(container, 'clientHeight', { configurable: true, value: 480 });
    act(() => window.dispatchEvent(new Event('resize')));

    expect(canvas?.width).toBe(640);
    expect(canvas?.height).toBe(480);
    expect(renderAll).toHaveBeenLastCalledWith(canvas, [element]);

    act(() => root.unmount());
  });
});
