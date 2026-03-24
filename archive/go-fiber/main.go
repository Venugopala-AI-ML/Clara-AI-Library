package main

import (
	"io"
	"log"
	"net/http"

	svc "go-fiber-app/services"

	"github.com/gofiber/fiber/v2"
)

type Handler struct {
	client *http.Client
}

func (h *Handler) getDiResultHandler(c *fiber.Ctx) error {
	file, err := c.FormFile("file")
	if err != nil {
		return err
	}

	fileData, err := file.Open()
	if err != nil {
		return err
	}
	defer fileData.Close()

	fileBytes, err := io.ReadAll(fileData)
	if err != nil {
		return err
	}

	diEndpoint := c.FormValue("di_endpoint")
	diKey := c.FormValue("di_key")

	var responseJson svc.AnalyzedResultStatus
	err = svc.ExtractEssentials(h.client, diEndpoint, diKey, svc.FileData{FileBytes: fileBytes,
		FileName: file.Filename}, &responseJson)
	if err != nil {
		return err
	}
	return c.JSON(responseJson.AnalyzeResult)
}

func healthCheckHandler(c *fiber.Ctx) error {
	return c.SendString("Ok!")
}

func main() {
	app := fiber.New(fiber.Config{
		BodyLimit: 100 * 1024 * 1024, // 100 MB limit
	})

	handler := Handler{client: &http.Client{}}
	app.Post("/get-di-result/go", handler.getDiResultHandler)
	app.Get("/chatgpt/api/health", healthCheckHandler)

	log.Fatal(app.Listen("0.0.0.0:5000"))
}
