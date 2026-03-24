import { useRef } from 'react';

const useDebounce = (fn: (...args: any[]) => void, debounceTime: number) => {
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  return (...args: any[]): any => {
    if (timer.current) {
      clearTimeout(timer.current);
    }
    timer.current = setTimeout(() => {
      fn(...args);
    }, debounceTime);
  };
};

export default useDebounce;
