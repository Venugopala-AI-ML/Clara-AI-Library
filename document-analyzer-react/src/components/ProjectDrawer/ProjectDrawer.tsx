import { TextInput } from '@mantine/core';
import CustomTreeNode from '@/models/CustomTreeNode';
import styles from './ProjectDrawer.module.css';
import FolderStructure from '../FolderStructure/FolderStructure';
import CreateNewProject from '../CreateNewProject/CreateNewProject';
import ProjectDrawerHeader from '../ProjectDrawerHeader/ProjectDrawerHeader';
import { useState } from 'react';
import deleteProject from '@/functions/deleteProject';
import { useNotification } from '../Common/Notifications/NotificationProvider';

interface ProjectDrawerProps {
  projects: CustomTreeNode[];
  setProjects: React.Dispatch<React.SetStateAction<CustomTreeNode[]>>;
}

const ProjectDrawer = ({ projects, setProjects }: ProjectDrawerProps): JSX.Element => {
  const [searchTerm, setSearchTerm] = useState<string>('');
  const { addNotification } = useNotification();

  const handleDeleteProject = async (projectId: number) => {
    try {
      setProjects(prevProjects => prevProjects.filter(p => p.id !== projectId));
      await deleteProject(String(projectId));
      addNotification({
        title: 'Success',
        message: `Project has been successfully deleted`,
        type: 'success',
        sticky: false,
      });
    } catch (error: any) {
      console.error('Error creating project:', error);

      const errorMessage = error.message || 'An error occurred while deleting the project.';
      addNotification({
        title: 'Error',
        message: `Failed to delete project with id:"${projectId}": ${errorMessage}`,
        type: 'danger',
        sticky: true,
      });
    }
  };

  const filteredProjects = projects.filter(
    project =>
      typeof project.label === 'string' &&
      project.label.toLowerCase().includes(searchTerm.toLowerCase()),
  );

  return (
    <div className={styles.trigger_drawer}>
      <ProjectDrawerHeader />
      <div className={styles.search_bar}>
        <TextInput
          radius="md"
          placeholder="Search"
          value={searchTerm}
          leftSection={
            <span className="material-symbols-outlined" style={{ color: '#1E49E2' }}>
              search
            </span>
          }
          onChange={event => setSearchTerm(event.currentTarget.value)}
        />
      </div>
      <div className={styles.project_list}>
        <CreateNewProject projects={projects} setProjects={setProjects} />
        <FolderStructure projects={filteredProjects} onDeleteProject={handleDeleteProject} />
      </div>
    </div>
  );
};

export default ProjectDrawer;
