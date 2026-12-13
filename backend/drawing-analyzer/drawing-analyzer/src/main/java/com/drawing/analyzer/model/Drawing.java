package com.drawing.analyzer.model;

import jakarta.persistence.*;
import lombok.Data;
import java.time.Instant;

@Entity
@Table(name = "drawings")
@Data
public class Drawing {
    @Id @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String fileName;
    private String filePath;
    private String contentType;
    private Integer imageWidth;
    private Integer imageHeight;

    // Title Block
    private String partNumber;
    private String revisionCode;
    private String material;
    private String scale;
    private String units;
    private String authorDate;
    @Column(nullable = false)
    private String assetType = "2D_IMAGE"; // "2D_IMAGE" or "3D_MODEL"

    private String renderFilename; // Converted .glb filename for 3D models

    @Column(columnDefinition = "TEXT")
    private String geometryMetricsJson; // Volume, surface area, XYZ dimensions JSON

    private Instant createdAt = Instant.now();
}