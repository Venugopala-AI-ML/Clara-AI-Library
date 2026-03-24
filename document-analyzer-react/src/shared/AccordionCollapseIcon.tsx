const AccordionCollapsePlusIcon = (): JSX.Element => {
  return (
    <div
      style={{
        border: '1px solid #C9D3F8',
        borderRadius: '4px',
        backgroundColor: '#FFFFFF',
        display: 'flex',
        alignItems: 'center',
      }}>
      <span className="material-symbols-outlined" style={{ color: '#1E49E2' }}>
        add
      </span>
    </div>
  );
};

const AccordionCollapseMinusIcon = (): JSX.Element => {
  return (
    <div
      style={{
        border: '1px solid #C9D3F8',
        borderRadius: '4px',
        backgroundColor: '#FFFFFF',
        display: 'flex',
        alignItems: 'center',
      }}>
      <span className="material-symbols-outlined" style={{ color: '#1E49E2' }}>
        remove
      </span>
    </div>
  );
};

export { AccordionCollapsePlusIcon, AccordionCollapseMinusIcon };
