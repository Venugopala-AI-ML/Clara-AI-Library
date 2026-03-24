package services

import (
	"bytes"
	"encoding/json"
	"fmt"
	"io"
	"mime/multipart"
	"net/http"
	"time"
)

type FileData struct {
	FileBytes []byte
	FileName  string
}

type Span struct {
	Offset int `json:"offset"`
	Length int `json:"length"`
}

type BoundingRegion struct {
	PageNumber int       `json:"pageNumber"`
	Polygon    []float64 `json:"polygon"`
}

type Paragraph struct {
	Spans           []Span           `json:"spans"`
	Content         string           `json:"content"`
	BoundingRegions []BoundingRegion `json:"boundingRegions,omitempty"`
	Role            *string          `json:"role,omitempty"`
}

type Cell struct {
	RowIndex        int              `json:"rowIndex"`
	ColumnIndex     int              `json:"columnIndex"`
	Content         string           `json:"content"`
	Spans           []Span           `json:"spans"`
	BoundingRegions []BoundingRegion `json:"boundingRegions,omitempty"`
	Elements        []string         `json:"elements,omitempty"`
	RowSpan         *int             `json:"rowSpan,omitempty"`
	ColumnSpan      *int             `json:"columnSpan,omitempty"`
	Kind            *string          `json:"kind,omitempty"`
}

type Caption struct {
	Content         string           `json:"content"`
	Spans           []Span           `json:"spans"`
	BoundingRegions []BoundingRegion `json:"boundingRegions,omitempty"`
	Elements        []string         `json:"elements,omitempty"`
}

type Footnote struct {
	Content         string           `json:"content"`
	Spans           []Span           `json:"spans"`
	BoundingRegions []BoundingRegion `json:"boundingRegions,omitempty"`
	Elements        []string         `json:"elements,omitempty"`
}

type Table struct {
	RowCount        int              `json:"rowCount"`
	ColumnCount     int              `json:"columnCount"`
	Cells           []Cell           `json:"cells"`
	Spans           []Span           `json:"spans"`
	BoundingRegions []BoundingRegion `json:"boundingRegions,omitempty"`
	Caption         *Caption         `json:"caption,omitempty"`
	Footnotes       []Footnote       `json:"footnotes,omitempty"`
}

type Figure struct {
	ID              string           `json:"id"`
	Spans           []Span           `json:"spans"`
	BoundingRegions []BoundingRegion `json:"boundingRegions,omitempty"`
	Elements        []string         `json:"elements,omitempty"`
}

type Section struct {
	Spans    []Span   `json:"spans"`
	Elements []string `json:"elements,omitempty"`
}

type AnalyzedResultEssentials struct {
	ModelID    string      `json:"modelId"`
	Tables     []Table     `json:"tables,omitempty"`
	Paragraphs []Paragraph `json:"paragraphs,omitempty"`
	Sections   []Section   `json:"sections,omitempty"`
	Figures    []Figure    `json:"figures,omitempty"`
}

type AnalyzedResultStatus struct {
	Status        string                    `json:"status"`
	AnalyzeResult *AnalyzedResultEssentials `json:"analyzeResult,omitempty"`
}

func ExtractEssentials(client *http.Client, apiEndpoint string, apiKey string, fileData FileData, responseJson *AnalyzedResultStatus) error {
	var requestBody bytes.Buffer
	writer := multipart.NewWriter(&requestBody)
	formFile, err := writer.CreateFormFile("file", fileData.FileName)
	if err != nil {
		fmt.Println("Error creating form file:", err)
		return err
	}
	fileBuf := bytes.NewBuffer(fileData.FileBytes)
	_, err = io.Copy(formFile, fileBuf)
	if err != nil {
		fmt.Println("Error copying file content:", err)
		return err
	}
	req, err := http.NewRequest("POST", apiEndpoint, &requestBody)
	if err != nil {
		return err
	}

	req.Header.Set("Ocp-Apim-Subscription-Key", apiKey)
	req.Header.Set("Content-Type", "application/octet-stream")
	resp, err := client.Do(req)
	if err != nil {
		return err
	}
	defer resp.Body.Close()

	if resp.StatusCode >= 400 {
		bodyBytes, _ := io.ReadAll(resp.Body)
		return fmt.Errorf("response: %s", string(bodyBytes))
	}

	operationLocation := resp.Header.Get("operation-location")
	if operationLocation == "" {
		return fmt.Errorf("operation location not found in response headers")
	}

	timeoutSeconds := 120
	pollingIntervalSeconds := 5
	startTime := time.Now()

	for {
		elapsedTime := time.Since(startTime).Seconds()
		if elapsedTime > float64(timeoutSeconds) {
			return fmt.Errorf("operation timed out after %.2f seconds", elapsedTime)
		}

		req, err := http.NewRequest("GET", operationLocation, nil)
		if err != nil {
			return err
		}

		req.Header.Set("Ocp-Apim-Subscription-Key", apiKey)
		resp, err := client.Do(req)
		if err != nil {
			return err
		}
		defer resp.Body.Close()

		if resp.StatusCode >= 400 {
			bodyBytes, _ := io.ReadAll(resp.Body)
			return fmt.Errorf("response: %s", string(bodyBytes))
		}
		if err := json.NewDecoder(resp.Body).Decode(responseJson); err != nil {
			fmt.Println(err)
			return err
		}
		switch responseJson.Status {
		case "succeeded":
			// if err := json.Unmarshal(bodyBytes, responseJson); err != nil {
			// 	return err
			// }
			return nil
		case "failed":

			return fmt.Errorf("request failed. Reason: %v", responseJson)
		}

		time.Sleep(time.Duration(pollingIntervalSeconds) * time.Second)
	}
}
