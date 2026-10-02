import { useState } from 'react';

export interface ToastMessage {
  id: string;
  title: string;
  type?: 'success' | 'error' | 'info' | 'warning';
  actionLabel?: string;
  onAction?: () => void;
}

// Global subscribers for toast events
type Listener = (toasts: ToastMessage[]) => void;
let listeners: Listener[] = [];
let toastQueue: ToastMessage[] = [];

function notify() {
  listeners.forEach((l) => l([...toastQueue]));
}

export function showToast(
  title: string,
  type: 'success' | 'error' | 'info' | 'warning' = 'info',
  actionLabel?: string,
  onAction?: () => void
) {
  const id = Math.random().toString(36).substring(2, 9);
  const toast: ToastMessage = { id, title, type, actionLabel, onAction };
  toastQueue = [...toastQueue, toast];
  notify();

  setTimeout(() => {
    toastQueue = toastQueue.filter((t) => t.id !== id);
    notify();
  }, 4000);
}

export function useToast() {
  const [toasts, setToasts] = useState<ToastMessage[]>(toastQueue);

  useEffectToast((newToasts) => {
    setToasts(newToasts);
  });

  const dismiss = (id: string) => {
    toastQueue = toastQueue.filter((t) => t.id !== id);
    notify();
  };

  return { toasts, dismiss, showToast };
}

function useEffectToast(listener: Listener) {
  listeners.push(listener);
  return () => {
    listeners = listeners.filter((l) => l !== listener);
  };
}
