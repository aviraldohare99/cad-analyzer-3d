package com.drawing.analyzer.service;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.MediaType;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.stereotype.Service;
import org.springframework.web.client.RestClient;
import tools.jackson.databind.JsonNode;

import java.net.http.HttpClient;
import java.nio.file.Path;
import java.util.Map;
import java.util.Set;

@Service
public class CadWorkerService {

    private static final Set<String> SUPPORTED_3D_EXTENSIONS = Set.of(".stl", ".obj", ".ply", ".glb", ".gltf");

    private final RestClient restClient;

    public CadWorkerService(@Value("${app.cad-worker.url}") String cadWorkerUrl) {
        HttpClient httpClient = HttpClient.newBuilder()
                .version(HttpClient.Version.HTTP_1_1)
                .build();
        this.restClient = RestClient.builder()
                .baseUrl(cadWorkerUrl)
                .requestFactory(new JdkClientHttpRequestFactory(httpClient))
                .build();
    }

    public boolean is3dModel(String filename) {
        if (filename == null) return false;
        String lower = filename.toLowerCase();
        return SUPPORTED_3D_EXTENSIONS.stream().anyMatch(lower::endsWith);
    }

    public JsonNode analyzeModel(Path filePath, String outputStem) {
        return restClient.post()
                .uri("/analyze")
                .contentType(MediaType.APPLICATION_JSON)
                .body(Map.of(
                        "file_path", filePath.toString(),
                        "output_name", outputStem
                ))
                .retrieve()
                .body(JsonNode.class);
    }

    public JsonNode diffModels(Path revAPath, Path revBPath, double tolerance) {
        return restClient.post()
                .uri("/diff")
                .contentType(MediaType.APPLICATION_JSON)
                .body(Map.of(
                        "rev_a_path", revAPath.toString(),
                        "rev_b_path", revBPath.toString(),
                        "tolerance", tolerance
                ))
                .retrieve()
                .body(JsonNode.class);
    }
}