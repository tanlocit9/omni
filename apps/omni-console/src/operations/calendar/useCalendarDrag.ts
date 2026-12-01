import {
  useEffect,
  useRef,
  type DragEvent,
  type MouseEvent,
  type PointerEvent,
} from 'react';

export function useCalendarDrag(
  cellSelector: string,
  onRange: (start: HTMLElement, end: HTMLElement) => void
) {
  const pointer = useRef<{ id: number; start: HTMLElement; end: HTMLElement }>(
    null
  );
  const dragged = useRef(false);

  useEffect(() => {
    function stopDrag(event: globalThis.PointerEvent) {
      if (pointer.current?.id === event.pointerId) pointer.current = null;
    }
    window.addEventListener('pointerup', stopDrag);
    window.addEventListener('pointercancel', stopDrag);
    return () => {
      window.removeEventListener('pointerup', stopDrag);
      window.removeEventListener('pointercancel', stopDrag);
    };
  }, []);

  function cellAt(event: PointerEvent) {
    if (!(event.target instanceof Element)) return null;
    return event.target.closest<HTMLElement>(cellSelector);
  }

  function startDrag(event: PointerEvent) {
    if (event.button !== 0) return;
    dragged.current = false;
    if (
      event.shiftKey ||
      event.ctrlKey ||
      event.metaKey ||
      event.pointerType === 'touch'
    )
      return;
    const cell = cellAt(event);
    if (!cell) return;
    pointer.current = { id: event.pointerId, start: cell, end: cell };
    if (event.pointerType === 'pen' && event.target instanceof Element) {
      if (event.target.hasPointerCapture(event.pointerId)) {
        event.target.releasePointerCapture(event.pointerId);
      }
    }
  }

  function updateDrag(event: PointerEvent) {
    const drag = pointer.current;
    if (!drag || drag.id !== event.pointerId) return;
    const end = cellAt(event);
    if (!end || drag.end === end) return;
    drag.end = end;
    dragged.current = true;
    onRange(drag.start, end);
  }

  function clickWasDrag(event: MouseEvent) {
    const wasDrag = dragged.current && event.detail > 0 && !event.shiftKey;
    dragged.current = false;
    return wasDrag;
  }

  return {
    clickWasDrag,
    handlers: {
      onPointerDown: startDrag,
      onPointerMove: (event: PointerEvent) => {
        if (event.buttons & 1) updateDrag(event);
      },
      onPointerUp: updateDrag,
      onDragStart: (event: DragEvent) => {
        if (pointer.current) event.preventDefault();
      },
    },
  };
}
