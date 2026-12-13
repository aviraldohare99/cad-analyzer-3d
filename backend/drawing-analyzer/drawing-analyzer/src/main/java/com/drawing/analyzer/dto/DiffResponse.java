package com.drawing.analyzer.dto;

import tools.jackson.databind.JsonNode;
import java.util.List;

public record DiffResponse(
        String assetType,
        List<BomChange> bomChanges,
        List<VisualChange> visualChanges,
        JsonNode diff3d
) {
    public record BomChange(String itemNumber, String changeType, String field, String oldValue, String newValue) {}
    public record VisualChange(String changeType, String description, int[] bbox) {}
}