import React, { useState, useEffect, ReactNode } from 'react';
import styles from './Accordion.module.css';
import { ChevronUp, ChevronDown } from 'lucide-react';
import { toTitleCase } from '@/utils/documentManagerUtils';

interface AccordionProps {
  label: string;
  secondLabel?: string;
  defaultCollapsed?: boolean;
  contentStyles?: React.CSSProperties;
  filterView?: React.ReactNode;
  filterCollapsed?: boolean;
  headerStyles?: React.CSSProperties;
  customHeader?: JSX.Element;
  headerContent?: JSX.Element;
  maxHeight?: string;
  headerDescription?: string;
  setIsOpen?: (isOpen: boolean) => void;
  lockOpen?: boolean;
  nochevron?: boolean;
  chevronExpanded?: React.ReactNode;
  chevronCollapsed?: React.ReactNode;
  chevronPosition?: 'left' | 'right';
  children: ReactNode;
}

export const Accordion: React.FC<AccordionProps> = ({
  label,
  defaultCollapsed = false,
  filterView,
  chevronExpanded,
  chevronCollapsed,
  chevronPosition,
  // filterCollapsed = true,
  maxHeight,
  headerContent,
  headerDescription,
  setIsOpen,
  nochevron,
  lockOpen,
  children,
  ...props
}) => {
  const [collapsed, setCollapsed] = useState(defaultCollapsed);
  // const [collapsedFilter, setCollapsedFilter] = useState(filterCollapsed);

  useEffect(() => {
    if (setIsOpen) {
      setIsOpen(!collapsed);
    }
    if (lockOpen) {
      setCollapsed(false);
    }
  }, [collapsed, lockOpen]);

  return (
    <div
      className={`${styles.accordion} ${collapsed ? styles.collapsed : styles.expanded}`}
      style={{ maxHeight }}>
      <div
        className={`${collapsed ? styles.header_container_closed : styles.header_container_open}`}
        style={props.headerStyles}>
        <div className={styles.header_title_container}>
          {chevronPosition === 'left' && (
            <div className={styles.header_icon} onClick={() => setCollapsed(prev => !prev)}>
              {collapsed ? chevronCollapsed : chevronExpanded}
            </div>
          )}
          <h6 className={styles.header_label}>
            {toTitleCase(label)}{' '}
            {props.secondLabel != '' && (
              <span className={styles.second_label}>{props.secondLabel}</span>
            )}{' '}
          </h6>
          <div style={{ flex: '1' }}>{headerContent}</div>
          <div className={styles.icons_container}>
            <div className={styles.header_icon}>
              {/* {props.customHeader
                ? props.customHeader
                : filterView != null && (
                    <ListFilter
                      onClick={() => setCollapsedFilter(!collapsedFilter)}
                      color="#B2B2B2"
                      width={15}
                      height={15}
                    />
                  )} */}
            </div>
            {nochevron && !chevronExpanded && !lockOpen && (
              <div className={styles.header_icon}>
                {collapsed == true ? (
                  <ChevronDown
                    color="#B2B2B2"
                    width={15}
                    height={15}
                    onClick={() => setCollapsed(false)}
                  />
                ) : (
                  <ChevronUp
                    onClick={() => setCollapsed(true)}
                    color="#B2B2B2"
                    width={15}
                    height={15}
                  />
                )}
              </div>
            )}
          </div>
        </div>
        {headerDescription && <div className={styles.header_description}>{headerDescription}</div>}
        {filterView && <div className={styles.header_filter_container}>{filterView}</div>}
      </div>
      {collapsed == false && (
        <div className={styles.content_container} style={{ ...props.contentStyles }}>
          {children}
        </div>
      )}
    </div>
  );
};
