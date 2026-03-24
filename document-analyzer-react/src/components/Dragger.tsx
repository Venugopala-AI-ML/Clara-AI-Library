import React, { useEffect, useRef, useState } from 'react';
import styles from './VerificationStation/VerificationStation.module.css';

interface Props {
  leftWidth: number;
  setLeftWidth: React.Dispatch<React.SetStateAction<number>>;
}

const Dragger = ({ leftWidth, setLeftWidth }: Props): JSX.Element => {
  const [dragging, setDragging] = useState<boolean>(false); // State to track whether we're dragging
  const dividerRef = useRef<HTMLDivElement | null>(null); // Reference to the divider
  const [mouseOffset, setMouseOffset] = useState<number>(0); // State to store the mouse offset
  const minLeftWidth = 300;
  // Function to handle mouse down event on the divider
  const onMouseDown = (e: React.MouseEvent<HTMLDivElement, MouseEvent>) => {
    setDragging(true);
    document.body.style.cursor = 'col-resize'; // Change cursor to indicate resizing
    e.preventDefault(); // Prevent default behavior
    const dividerRect = dividerRef.current?.getBoundingClientRect();
    if (dividerRect) {
      // Store the offset distance between the mouse and the divider's left edge
      const offset = e.clientX - dividerRect.left - leftWidth;
      setMouseOffset(offset);
    }
  };

  // Function to handle mouse move event
  const onMouseMove = (e: MouseEvent) => {
    if (!dragging || !dividerRef.current) return;

    // Calculate the new width based on the mouse's position
    const dividerRect = dividerRef.current.getBoundingClientRect();
    const newWidth = e.clientX - dividerRect.left - mouseOffset;

    // Ensure the new width stays within bounds
    const clampedWidth = Math.max(newWidth, minLeftWidth);
    setLeftWidth(clampedWidth); // Update the left width
  };

  // Function to handle mouse up event
  const onMouseUp = () => {
    setDragging(false);
    document.body.style.cursor = 'default'; // Reset cursor
  };

  // Attach mousemove and mouseup events to the document
  useEffect(() => {
    if (dragging) {
      document.addEventListener('mousemove', onMouseMove);
      document.addEventListener('mouseup', onMouseUp);
    } else {
      document.removeEventListener('mousemove', onMouseMove);
      document.removeEventListener('mouseup', onMouseUp);
    }
    return () => {
      document.removeEventListener('mousemove', onMouseMove);
      document.removeEventListener('mouseup', onMouseUp);
    };
  }, [dragging]);
  return (
    <div
      ref={dividerRef}
      className={styles.divider}
      onMouseDown={onMouseDown}
      style={{ left: `${leftWidth}px` }}
    />
  );
};

export default Dragger;
