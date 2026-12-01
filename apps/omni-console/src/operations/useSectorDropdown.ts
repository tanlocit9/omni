import { useEffect, useRef } from 'react';

export function useSectorDropdown() {
  const dropdown = useRef<HTMLDetailsElement>(null);

  useEffect(() => {
    function closeOutside(event: PointerEvent) {
      const details = dropdown.current;
      if (
        details?.open &&
        event.target instanceof Node &&
        !details.contains(event.target)
      )
        details.open = false;
    }

    function closeOnEscape(event: KeyboardEvent) {
      const details = dropdown.current;
      if (!details?.open || event.key !== 'Escape') return;
      details.open = false;
      details.querySelector('summary')?.focus();
      event.preventDefault();
    }

    document.addEventListener('pointerdown', closeOutside);
    document.addEventListener('keydown', closeOnEscape);
    return () => {
      document.removeEventListener('pointerdown', closeOutside);
      document.removeEventListener('keydown', closeOnEscape);
    };
  }, []);

  return dropdown;
}
