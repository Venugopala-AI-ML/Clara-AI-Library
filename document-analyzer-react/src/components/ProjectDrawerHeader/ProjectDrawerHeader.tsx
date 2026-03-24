import styles from './ProjectDrawerHeader.module.css';
const ProjectDrawerHeader = (): JSX.Element => {
  return (
    <div className={styles.drawer_header_container}>
      <div style={{ flex: '1 1 0', display: 'flex', gap: '0.375rem', alignItems: 'center' }}>
        <span className="material-symbols-outlined" style={{ width: '1.25rem', height: '1.25rem' }}>
          inventory
        </span>
        <div className={styles.header_text}>My Projects</div>
      </div>
    </div>
  );
};
export default ProjectDrawerHeader;
