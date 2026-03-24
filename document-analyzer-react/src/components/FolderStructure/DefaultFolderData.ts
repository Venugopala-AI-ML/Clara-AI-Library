import { TreeNodeData } from '@mantine/core';

const defaultFolderData: TreeNodeData[] = [
  {
    label: 'Client A Q1 2023',
    value: 'client-a-q1-2023',
    children: [
      {
        label: 'Invoice Review',
        value: 'invoice-review',
        children: [
          { label: 'Expense_report_Dec23.pdf', value: 'invoice-review/expense_report_dec23.pdf' },
          { label: 'Invoice_1.pdf', value: 'invoice-review/invoice_1.pdf' },
        ],
      },
      {
        label: 'Phase1 Expense Vouching',
        value: 'phase1-expense-vouching',
        children: [
          {
            label: 'Expense_report_Jan24.pdf',
            value: 'phase1-expense-vouching/expense_report_jan24.pdf',
          },
          { label: 'Invoice_2.pdf', value: 'phase1-expense-vouching/invoice_2.pdf' },
        ],
      },
    ],
  },
];

export default defaultFolderData;
