import { useEffect, useState } from 'react';
import { Breadcrumbs } from '@mantine/core';
import { useParams, useNavigate } from 'react-router-dom';
import { Home } from 'lucide-react';
import styles from '@/components/Layout/Layout.module.css';

const BreadcrumbComponent: React.FC = () => {
  const { ProjectID, ProjectName, runID, runName } = useParams();
  const navigate = useNavigate();
  const [crumbs, setCrumbs] = useState<React.ReactNode[]>([]);

  const handleHomeClick = () => {
    navigate('/');
  };

  const handleProjectClick = () => {
    if (!ProjectName) return;
    const encodedProjectName = encodeURIComponent(ProjectName);
    navigate(`/Projects/${ProjectID}/${encodedProjectName}`);
  };

  const handleVerificationStationClick = () => {
    if (!ProjectName || !runName) return;
    const encodedProjectName = encodeURIComponent(ProjectName);
    const encodedRunName = encodeURIComponent(runName);
    navigate(`/VerificationStation/${ProjectID}/${encodedProjectName}/${runID}/${encodedRunName}`);
  };

  const homeCrumb = (
    <a key="home" className={styles.breadcrumb_anchor} onClick={handleHomeClick}>
      <Home color="#0C233C" size={15} />
    </a>
  );

  const projectCrumb = (
    <a key="project" className={styles.breadcrumb_anchor} onClick={handleProjectClick}>
      Project: {ProjectName}
    </a>
  );

  const verificationStationCrumb = (
    <a
      key="verificationStation"
      className={styles.breadcrumb_anchor}
      onClick={handleVerificationStationClick}>
      Run: {runName}
    </a>
  );

  useEffect(() => {
    if (ProjectID) {
      setCrumbs([projectCrumb]);
    }
    if (runID) {
      setCrumbs([projectCrumb, verificationStationCrumb]);
    }
  }, [ProjectID, runID]);

  return (
    <Breadcrumbs separator="→" separatorMargin="md" mt="xs">
      {homeCrumb}
      {crumbs}
    </Breadcrumbs>
  );
};

export default BreadcrumbComponent;
