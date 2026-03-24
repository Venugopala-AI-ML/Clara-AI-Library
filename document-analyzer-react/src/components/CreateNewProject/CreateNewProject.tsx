import { useEffect, useRef, useState } from 'react';
import styles from './CreateNewProject.module.css';
import { TextInput } from '@mantine/core';
import createProject from '../../functions/createProject';
import CustomTreeNode from '../../models/CustomTreeNode';
import { useNotification } from '../Common/Notifications/NotificationProvider';

interface CreateNewProjectProps {
  projects: CustomTreeNode[];
  setProjects: React.Dispatch<React.SetStateAction<CustomTreeNode[]>>;
}

const CreateNewProject = ({ projects, setProjects }: CreateNewProjectProps): JSX.Element => {
  // We no longer use addNotification for duplicates, but we keep the context requirement
  // if other notifications are still needed for real errors.
  const { addNotification } = useNotification();

  const [isAddNewProject, setIsAddNewProject] = useState(false);
  const [newProjectName, setNewProjectName] = useState('');
  const [inputError, setInputError] = useState<string | undefined>(undefined);
  const inputRef = useRef<HTMLInputElement>(null);

  const projectCreationHandler = async () => {
    if (inputError) return;
    // Check for duplicate project name
    if (projects.some(project => project.label?.toLowerCase() === newProjectName.toLowerCase())) {
      // handle duplicate
      // handle duplicate
      setInputError('A project with this name already exists.');
      return;
    }

    // No duplicates, proceed with creation
    try {
      const createdProjectId = await createProject(newProjectName);
      const newProject = {
        label: newProjectName,
        value: newProjectName,
        id: createdProjectId,
      };
      setProjects(prev => [...prev, newProject]);
      // If successful, close the input and reset error
      setIsAddNewProject(false);
      setInputError(undefined);
    } catch (error: any) {
      console.error('Error creating project:', error);

      const errorMessage = error.message || 'An error occurred while creating the project.';
      addNotification({
        title: 'Error',
        message: `Failed to create project "${newProjectName}": ${errorMessage}`,
        type: 'danger',
        sticky: true,
      });
    }
  };

  const handleKeyPress = (event: React.KeyboardEvent<HTMLInputElement>) => {
    if (event.key === 'Enter') {
      projectCreationHandler();
    }
  };

  useEffect(() => {
    if (isAddNewProject && inputRef.current) {
      inputRef.current.focus();
    }
  }, [isAddNewProject]);

  const handleBlur = () => {
    // If the project wasn't created or changed,
    // close the input and reset errors.
    setIsAddNewProject(false);
    setInputError(undefined);
  };

  return (
    <div>
      <div className={styles.new_project_button} onClick={() => setIsAddNewProject(prev => !prev)}>
        <span className={styles.new_project_text}>
          Create New Project
          <span
            className="material-symbols-outlined"
            style={{ color: 'var(--mantine-color-CobaltBlue-5)' }}>
            add
          </span>
        </span>
      </div>
      {isAddNewProject && (
        <div onBlur={handleBlur}>
          <TextInput
            placeholder="New Project"
            ref={inputRef}
            onKeyDown={handleKeyPress}
            onChange={event => {
              const value = event.target.value.trim();

              setNewProjectName(value);

              // Clear error if previously set
              if (inputError) {
                setInputError(undefined);
              }
            }}
            error={inputError}
          />
        </div>
      )}
    </div>
  );
};

export default CreateNewProject;
