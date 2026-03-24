import React, { useState, useEffect, useMemo } from 'react';
import { Button } from '@mantine/core';
import { House } from 'lucide-react';
import KPMGLogo from '@/assets/KPMG_logo.svg';
import KPMGLoad from '@/assets/KPMG_load.svg';
import styles from '@/components/Layout/Layout.module.css';
import { useNavigate, Outlet, useLocation } from 'react-router-dom';
import ProjectDrawer from '../ProjectDrawer/ProjectDrawer';
import BreadcrumbComponent from './BreadcrumbComponent';
import MsalSingleton from '@/msalSingleton';
import Modal from './../Common/Modal/Modal';
import { useDisclosure } from '@mantine/hooks';
import fetchDisclaimerText from '@/functions/fetchDisclaimerText';
import {
  NotificationProvider,
  useNotification,
} from '../Common/Notifications/NotificationProvider';
import disclaimerAccept from '@/functions/disclaimerAccept';
import CustomTreeNode from '@/models/CustomTreeNode';
import fetchProjects from '../../functions/fetchProjects';
import DOMPurify from 'dompurify';

const msalInstance = MsalSingleton.getInstance();

const Layout: React.FC = () => {
  const [opened, { open, close }] = useDisclosure(false);
  const [isDrawerOpen, setIsDrawerOpen] = useState(true);
  const navigate = useNavigate();
  const [disclaimerText, setDisclaimerText] = useState<string>('');
  const [projects, setProjects] = useState<CustomTreeNode[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(true);
  const userDetails = msalInstance.getMsalApp().getActiveAccount();
  const [disclaimerId, setDisclaimerId] = useState<number>(0);
  const { addNotification } = useNotification();
  const location = useLocation();
  const isVerificationRoute = useMemo(() => {
    const path = location.pathname.split('/')[1]?.toLowerCase();
    return path === 'verificationstation';
  }, [location.pathname]);
  const userName = userDetails?.name ?? '';

  useEffect(() => {
    (async () => {
      try {
        const disclaimer = await fetchDisclaimerText();
        setDisclaimerText(disclaimer.disclaimer);
        setDisclaimerId(disclaimer.latest_version);
        setIsLoading(false);
        // Now that we have the disclaimer text, we can show the modal
        if (window.location.pathname === '/Projects') {
          open();
        }
      } catch (error: any) {
        console.error('Error fetching disclaimer text:', error);
        const errorMessage =
          error.message || 'An error occurred while fetching the disclaimer text.';
        addNotification({
          title: 'Error',
          message: errorMessage,
          type: 'danger',
          sticky: true,
        });
        setIsLoading(true);
      }
      try {
        const projects = await fetchProjects();
        setProjects(projects);
      } catch (error: any) {
        console.error('Error fetching projects:', error);
        const errorMessage = error.message || 'An error occurred while fetching projects.';
        addNotification({
          title: 'Error',
          message: errorMessage,
          type: 'danger',
          sticky: true,
        });
      }
    })();
  }, []);

  useEffect(() => {
    if (isVerificationRoute) {
      setIsDrawerOpen(false);
    } else {
      setIsDrawerOpen(true);
    }
  }, [isVerificationRoute]);

  const content = (
    <>
      <div className={styles.modal_content_div}>
        <div
          className={styles.modal_para}
          dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(disclaimerText) }}
        />
      </div>
      <div className={styles.modal_button_div}>
        <Button
          className={styles.modal_button}
          onClick={() => {
            try {
              disclaimerAccept(disclaimerId);
              close();
            } catch (error: any) {
              console.error('Error accepting disclaimer:', error);
              const errorMessage =
                error.message || 'An error occurred while logging disclaimer acceptance.';
              addNotification({
                title: 'Error',
                message: errorMessage,
                type: 'danger',
                sticky: true,
              });
            }
          }}>
          Accept
        </Button>
      </div>
    </>
  );

  const triggerDrawer = () => {
    setIsDrawerOpen(prev => !prev);
  };

  // If still loading the disclaimer text, show a loading state instead of the entire layout.
  if (isLoading) {
    return (
      <div className={styles.loading_container}>
        <img src={KPMGLoad} alt="KPMG Logo" className={`${styles.loading_logo} ${styles.pulse}`} />
      </div>
    );
  }

  return (
    <NotificationProvider>
      <div className={styles.page_container}>
        <div className={styles.header}>
          <div className={styles.header_settings}>
            <img className={styles.kpmg} src={KPMGLogo} alt="kpmglogo" />
            <div className={styles.divider}></div>
            <div className={styles.title}>Document Analyzer</div>
          </div>
          <div>
            <div className={styles.header_settings}>
              <div>
                <div className={styles.menu}>
                  <div>{userName}</div>
                </div>
              </div>
            </div>
          </div>
        </div>
        <div className={styles.content_container}>
          <div className={styles.left_bar}>
            <div className={styles.bar_icons}>
              <div>
                <House
                  color="#B2B2B2"
                  style={{ cursor: 'pointer' }}
                  onClick={() => navigate('/')}
                />
              </div>
            </div>
            <div className={styles.bar_icons}>
              <div className={styles.horizontal_divider}></div>
              <div style={{ fontSize: 'clamp(1rem, 2vw, 2rem)', display: 'inline-block' }}>
                <span
                  className={`material-symbols-outlined ${isDrawerOpen ? styles.selectedChevron : styles.unselectedChevron}`}
                  onClick={triggerDrawer}>
                  keyboard_double_arrow_right
                </span>
              </div>
            </div>
          </div>
          <div className={styles.main_center}>
            <div className={styles.main_toolbar}>
              <BreadcrumbComponent />
              <p className={styles.nav_disclaimer} onClick={open}>
                <span className={styles.nav_description}>Acceptable Use</span>
                <span className={styles.nav_description}> Disclaimer</span>
              </p>
              <Modal
                opened={opened}
                onClose={close}
                width="800px"
                title="Acceptable Use Disclaimer"
                content={content}
                classNames={{
                  header: styles.modalHeader,
                  title: styles.modalTitle,
                  body: styles.modalLink,
                }}
              />
            </div>
            <div className={styles.main_content}>
              {isDrawerOpen && <ProjectDrawer projects={projects} setProjects={setProjects} />}
              <Outlet />
            </div>
          </div>
        </div>
      </div>
    </NotificationProvider>
  );
};

export default Layout;
