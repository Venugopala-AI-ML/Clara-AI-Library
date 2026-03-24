import { useState } from 'react';
import { Group, RenderTreeNodePayload, Tree, useTree, Button, Modal } from '@mantine/core';
import { useDisclosure } from '@mantine/hooks';
import classes from './FolderStructure.module.css';
import CustomTreeNode from '../../models/CustomTreeNode';
import { useNavigate, useParams } from 'react-router-dom';
import { TriangleAlert } from 'lucide-react';

interface FileIconProps {
  selected: boolean;
}

interface FolderStructureProps {
  projects: CustomTreeNode[];
  onDeleteProject?: (projectId: number) => void;
}

function FileIcon({ selected }: FileIconProps) {
  const iconColor = selected
    ? 'var(--mantine-color-CobaltBlue-5)'
    : 'var(--mantine-color-Neutral-5)';

  return (
    <span className="material-symbols-outlined" style={{ color: iconColor }}>
      inventory
    </span>
  );
}

interface DeleteConfirmationWarningProps {
  projectName: string;
  onConfirm: () => void;
  handleClose: () => void;
}

// This component is similar in style and structure to ReclassificationWarning
const DeleteConfirmationWarning: React.FC<DeleteConfirmationWarningProps> = ({
  projectName,
  onConfirm,
  handleClose,
}) => {
  return (
    <div className={classes.notification_bg_color}>
      <div className={classes.card_top_container}>
        <div className={`${classes.notification_container} ${classes.warning_card}`}>
          <div className={classes.card_content_container}>
            <div className={classes.card_icon_container}>
              <TriangleAlert size={16.667} color="#EEB82A" />
            </div>
            <div className={classes.card_body}>
              <div className={classes.card_title}>
                Warning: Deleting this project cannot be undone.
              </div>
              <div>
                Are you sure you want to delete <strong>{projectName}</strong>?
              </div>
            </div>
          </div>
        </div>
      </div>
      <div className={classes.card_button_container}>
        <div className={classes.card_button_section}>
          <Button variant="outline" onClick={handleClose}>
            Cancel
          </Button>
          <Button onClick={onConfirm}>Yes</Button>
        </div>
      </div>
    </div>
  );
};

const FolderStructure: React.FC<FolderStructureProps> = ({ projects, onDeleteProject }) => {
  const navigate = useNavigate();
  const tree = useTree({ multiple: false });
  const { ProjectID: currentProjectId } = useParams();

  // Use Mantine's useDisclosure hook for managing modal open/close
  const [opened, { open, close }] = useDisclosure(false);
  const [selectedProject, setSelectedProject] = useState<CustomTreeNode | null>(null);

  const Leaf = ({ node, elementProps, selected }: RenderTreeNodePayload) => {
    const customNode = node as CustomTreeNode;

    const handleSelectedNode = () => {
      tree.toggleSelected(customNode.value);
      const encodedValue = encodeURIComponent(customNode.value);
      navigate(`/Projects/${customNode.id}/${encodedValue}`);
    };

    const handleDeleteClick = (event: React.MouseEvent) => {
      event.stopPropagation();
      setSelectedProject(customNode);
      open(); // Open the modal
    };

    const { className, ...restProps } = elementProps;
    const combinedClassName = [classes['project-row'], className].filter(Boolean).join(' ');

    return (
      <div className={combinedClassName} {...restProps} onClick={handleSelectedNode}>
        <Group gap={5}>
          <FileIcon selected={selected} />
          {node.label}
        </Group>
        <span
          className={`material-symbols-outlined ${classes['delete-icon']}`}
          onClick={handleDeleteClick}
          title="Delete Project"
          style={{ fontSize: '18px' }}>
          close
        </span>
      </div>
    );
  };

  const handleConfirmDelete = () => {
    if (selectedProject && onDeleteProject) {
      onDeleteProject(selectedProject.id);

      if (String(selectedProject.id) === String(currentProjectId)) {
        navigate('/Projects');
      }
    }
    close();
    setSelectedProject(null);
  };

  const handleCancelDelete = () => {
    close();
    setSelectedProject(null);
  };

  return (
    <>
      {projects && projects.length > 0 ? (
        <Tree
          tree={tree}
          classNames={classes}
          selectOnClick
          clearSelectionOnOutsideClick
          data={projects}
          renderNode={payload => <Leaf {...payload} />}
        />
      ) : (
        <div>No projects available</div>
      )}

      <Modal.Root centered opened={opened} onClose={handleCancelDelete} size="auto">
        <Modal.Body>
          <Modal.Overlay>
            <Modal.Content>
              <div className={classes.reclassification_container}>
                {selectedProject && (
                  <DeleteConfirmationWarning
                    projectName={selectedProject.label}
                    handleClose={handleCancelDelete}
                    onConfirm={handleConfirmDelete}
                  />
                )}
              </div>
            </Modal.Content>
          </Modal.Overlay>
        </Modal.Body>
      </Modal.Root>
    </>
  );
};

export default FolderStructure;
