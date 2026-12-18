import { useCallback, useEffect, useReducer, useRef, useState } from 'react';

import { getUserId, getUserName } from '../services/session';
import { createWhiteboardSocket, sendClear, sendDraw } from '../services/whiteboardSocket';
import { initialWhiteboardState, whiteboardReducer } from '../services/whiteboardProtocol';
import type { DrawElement, ServerMessage } from '../types';

export type ConnectionStatus = 'connecting' | 'online' | 'offline';

/** Подключение к комнате и действия пользователя на доске. */
export function useWhiteboard(roomId: string) {
  const socketRef = useRef<WebSocket | null>(null);
  const [board, dispatch] = useReducer(whiteboardReducer, initialWhiteboardState);
  const [connection, setConnection] = useState({
    roomId,
    status: 'connecting' as ConnectionStatus,
  });
  const status = connection.roomId === roomId ? connection.status : 'connecting';

  useEffect(() => {
    if (!roomId) {
      return;
    }

    dispatch({ type: 'reset' });

    const socket = createWhiteboardSocket({
      roomId,
      userId: getUserId(),
      userName: getUserName(),
      onMessage: (message: ServerMessage) => dispatch({ type: 'server_message', message }),
      onOpen: () => setConnection({ roomId, status: 'online' }),
      onClose: () => setConnection({ roomId, status: 'offline' }),
      onError: () => dispatch({ type: 'error', message: 'Не удалось подключиться к серверу' }),
    });
    socketRef.current = socket;

    return () => {
      const current = socketRef.current;
      socketRef.current = null;
      if (current) {
        current.onopen = null;
        current.onmessage = null;
        current.onclose = null;
        current.onerror = null;
        current.close();
      }
    };
  }, [roomId]);

  const addElement = useCallback((element: DrawElement) => {
    dispatch({
      type: 'server_message',
      message: { type: 'draw', element, from: element.author_id ?? '' },
    });
    if (socketRef.current) {
      sendDraw(socketRef.current, element);
    }
  }, []);

  const clearBoard = useCallback(() => {
    dispatch({ type: 'server_message', message: { type: 'clear', from: '' } });
    if (socketRef.current) {
      sendClear(socketRef.current);
    }
  }, []);

  return {
    elements: board.elements,
    participants: board.participants,
    status,
    error: board.error,
    addElement,
    clearBoard,
  };
}
