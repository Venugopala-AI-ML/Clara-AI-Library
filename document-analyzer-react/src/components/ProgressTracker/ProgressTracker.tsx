import { useState } from 'react';
import { Stepper } from '@mantine/core';
import styles from './ProgressTracker.module.css';
interface ProgressTrackerProps {
  setIsStepperOpen: React.Dispatch<React.SetStateAction<boolean>>;
}
const ProgressTracker = ({ setIsStepperOpen }: ProgressTrackerProps): JSX.Element => {
  const [active, setActive] = useState(1);

  return (
    <div className={styles.container}>
      <Stepper active={active} onStepClick={setActive} orientation="vertical">
        <Stepper.Step label="Step 1" description="Create an account" />
        <Stepper.Step label="Step 2" description="Verify email" />
        <Stepper.Step label="Step 3" description="Get full access" />
      </Stepper>
      <div className={styles.chevron} onClick={() => setIsStepperOpen((prev: boolean) => !prev)}>
        <span className="material-symbols-outlined chevron">chevron_left</span>
      </div>
    </div>
  );
};
export default ProgressTracker;
