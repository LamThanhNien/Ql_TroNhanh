"use client";

import { useEffect, useState } from "react";

/**
 * Returns a debounced copy of `value` that only updates after the given delay
 * has elapsed without a change. Useful for search-as-you-type inputs to avoid
 * firing a query on every keystroke.
 */
export function useDebouncedValue<T>(value: T, delay = 300): T {
  const [debounced, setDebounced] = useState(value);

  useEffect(() => {
    const id = setTimeout(() => setDebounced(value), delay);
    return () => clearTimeout(id);
  }, [value, delay]);

  return debounced;
}
