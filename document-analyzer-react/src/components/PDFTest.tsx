import { useRef } from 'react';
import '@/App.css';
import {
  PdfViewerComponent,
  Toolbar,
  Magnification,
  Navigation,
  LinkAnnotation,
  BookmarkView,
  ThumbnailView,
  Print,
  TextSelection,
  Annotation,
  TextSearch,
  FormFields,
  FormDesigner,
  Inject,
} from '@syncfusion/ej2-react-pdfviewer';

export interface PDFCoordinates {
  x: number;
  y: number;
  width: number;
  height: number;
}

export interface BoxProps {
  coordinates: PDFCoordinates;
  url: string;
  searchTerm: string;
}

const PDFTest = (): JSX.Element => {
  const pdfViewerRef = useRef(null);
  //   const [base64Url, setBase64Url] = useState<any>();

  const deleteAnnotation = () => {
    if (pdfViewerRef.current) {
      const instance = pdfViewerRef.current as any;
      instance.annotation.clearSelection();
      instance.deleteAnnotations();
    } else {
      // console.log('PDF viewer ref is not available'); //implement error boundry
    }
  };

  const addAnnotation = () => {
    if (pdfViewerRef.current) {
      const instance = pdfViewerRef.current as any;
      instance.annotation.addAnnotation('Highlight', {
        bounds: [
          {
            x: 34,
            y: 346,
            width: 234,
            height: 346,
          },
        ],
        pageIndex: 0, // pageIndex starts from 0
      });
    } else {
      // console.log('PDF viewer ref is not available'); //implement error boundry
    }
  };

  function pageRenderComplete() {
    addAnnotation();
  }

  return (
    <div>
      <PdfViewerComponent
        id="pdfViewer"
        ref={pdfViewerRef}
        pageRenderComplete={pageRenderComplete}
        documentPath={'http://localhost:5387/pdftest'}
        resourceUrl="https://cdn.syncfusion.com/ej2/24.1.41/dist/ej2-pdfviewer-lib"
        style={{ height: '1000px', width: '1000px' }}>
        <Inject
          services={[
            Toolbar,
            Magnification,
            Navigation,
            Annotation,
            LinkAnnotation,
            BookmarkView,
            ThumbnailView,
            Print,
            TextSelection,
            TextSearch,
            FormFields,
            FormDesigner,
          ]}
        />
      </PdfViewerComponent>

      <button onClick={addAnnotation}>Add Annotations</button>
      <button onClick={deleteAnnotation}>Delete Annotation</button>
    </div>
  );
};

export default PDFTest;
