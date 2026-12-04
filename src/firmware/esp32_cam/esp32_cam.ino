#include <WiFi.h>
#include <esp_camera.h>
#include <esp_http_server.h>

#include "camera_settings.h"

// AI Thinker ESP32-CAM + OV2640. The separate WROOM-32 runs the legs.
static httpd_handle_t server = nullptr;
static httpd_handle_t video_server = nullptr;

static bool authorized(httpd_req_t *request) {
  char token[sizeof(CAMERA_TOKEN)];
  return httpd_req_get_hdr_value_str(request, "X-Felix-Camera-Token", token, sizeof(token)) == ESP_OK &&
         strcmp(token, CAMERA_TOKEN) == 0;
}

static esp_err_t reject(httpd_req_t *request) {
  httpd_resp_set_status(request, "401 Unauthorized");
  return httpd_resp_sendstr(request, "Camera token required");
}

static esp_err_t capture(httpd_req_t *request) {
  if (!authorized(request)) return reject(request);
  camera_fb_t *frame = esp_camera_fb_get();
  if (frame == nullptr) {
    httpd_resp_set_status(request, "503 Service Unavailable");
    return httpd_resp_sendstr(request, "Capture unavailable");
  }
  httpd_resp_set_type(request, "image/jpeg");
  httpd_resp_set_hdr(request, "Cache-Control", "no-store");
  const esp_err_t result = httpd_resp_send(request, reinterpret_cast<const char *>(frame->buf), frame->len);
  esp_camera_fb_return(frame);
  return result;
}

static esp_err_t stream(httpd_req_t *request) {
  if (!authorized(request)) return reject(request);
  httpd_resp_set_type(request, "multipart/x-mixed-replace; boundary=felixframe");
  httpd_resp_set_hdr(request, "Cache-Control", "no-store");
  while (WiFi.isConnected()) {
    camera_fb_t *frame = esp_camera_fb_get();
    if (frame == nullptr) break;
    char header[128];
    const int length = snprintf(header, sizeof(header),
        "--felixframe\r\nContent-Type: image/jpeg\r\nContent-Length: %zu\r\n\r\n", frame->len);
    esp_err_t result = httpd_resp_send_chunk(request, header, length);
    if (result == ESP_OK) {
      result = httpd_resp_send_chunk(request, reinterpret_cast<const char *>(frame->buf), frame->len);
    }
    esp_camera_fb_return(frame);
    if (result != ESP_OK) return result;
    result = httpd_resp_send_chunk(request, "\r\n", 2);
    if (result != ESP_OK) return result;
    delay(160);
  }
  return httpd_resp_send_chunk(request, nullptr, 0);
}

void setup() {
  Serial.begin(115200);
  if (strlen(CAMERA_TOKEN) < 16 || strcmp(CAMERA_TOKEN, "REPLACE_WITH_A_PRIVATE_TOKEN") == 0) {
    Serial.println("Configure a private camera token first.");
    return;
  }

  camera_config_t config{};
  config.pin_pwdn = 32;
  config.pin_reset = -1;
  config.pin_xclk = 0;
  config.pin_sccb_sda = 26;
  config.pin_sccb_scl = 27;
  config.pin_d0 = 5;
  config.pin_d1 = 18;
  config.pin_d2 = 19;
  config.pin_d3 = 21;
  config.pin_d4 = 36;
  config.pin_d5 = 39;
  config.pin_d6 = 34;
  config.pin_d7 = 35;
  config.pin_vsync = 25;
  config.pin_href = 23;
  config.pin_pclk = 22;
  config.xclk_freq_hz = 20000000;
  config.ledc_timer = LEDC_TIMER_0;
  config.ledc_channel = LEDC_CHANNEL_0;
  config.pixel_format = PIXFORMAT_JPEG;
  config.frame_size = FRAMESIZE_QVGA;
  config.jpeg_quality = 12;
  config.fb_count = 1;
  config.fb_location = psramFound() ? CAMERA_FB_IN_PSRAM : CAMERA_FB_IN_DRAM;
  config.grab_mode = CAMERA_GRAB_WHEN_EMPTY;
  if (esp_camera_init(&config) != ESP_OK) {
    Serial.println("Camera initialization failed.");
    return;
  }

  WiFi.mode(WIFI_STA);
  WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
  if (WiFi.waitForConnectResult() != WL_CONNECTED) {
    Serial.println("Wi-Fi connection failed.");
    return;
  }

  httpd_config_t http = HTTPD_DEFAULT_CONFIG();
  http.server_port = 81;
  if (httpd_start(&server, &http) != ESP_OK) {
    Serial.println("HTTP server failed.");
    return;
  }
  httpd_uri_t endpoint{};
  endpoint.uri = "/capture";
  endpoint.method = HTTP_GET;
  endpoint.handler = capture;
  if (httpd_register_uri_handler(server, &endpoint) != ESP_OK) {
    httpd_stop(server);
    Serial.println("Capture endpoint failed.");
    return;
  }
  http.server_port = 82;
  http.ctrl_port++;
  http.send_wait_timeout = 3;
  if (httpd_start(&video_server, &http) == ESP_OK) {
    endpoint.uri = "/stream";
    endpoint.handler = stream;
    if (httpd_register_uri_handler(video_server, &endpoint) == ESP_OK) {
      Serial.printf("Live video: http://%s:82/stream\n", WiFi.localIP().toString().c_str());
    } else {
      httpd_stop(video_server);
      Serial.println("Video endpoint failed.");
    }
  }
  Serial.printf("Camera ready: http://%s:81/capture\n", WiFi.localIP().toString().c_str());
}

void loop() {
  delay(1000);
}
