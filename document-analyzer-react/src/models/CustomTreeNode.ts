import { TreeNodeData } from '@mantine/core';

export default interface CustomTreeNode extends TreeNodeData {
  id: number;
  label: string;
}
