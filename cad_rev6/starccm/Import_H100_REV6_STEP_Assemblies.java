// Simcenter STAR-CCM+ Java macro template.
// Imports each independently named STEP assembly as a separate CAD part.
// API signature is based on the PartImportManager.importCadPart example;
// verify against the Javadoc shipped with the user's installed STAR-CCM+ release.

package macro;

import java.io.File;
import java.util.Arrays;
import java.util.Comparator;
import java.util.Collection;
import java.util.ArrayList;
import star.common.*;
import star.base.neo.*;
import star.cadmodeler.*;
import star.meshing.*;

public class Import_H100_REV6_STEP_Assemblies extends StarMacro {

    @Override
    public void execute() {
        Simulation sim = getActiveSimulation();
        String root = resolvePath(".");
        File stepDir = new File(root, "step/assemblies");
        if (!stepDir.isDirectory()) {
            throw new RuntimeException("STEP directory not found: " + stepDir.getAbsolutePath());
        }

        File[] files = stepDir.listFiles();
        if (files == null) {
            throw new RuntimeException("Cannot list STEP directory: " + stepDir.getAbsolutePath());
        }
        Arrays.sort(files, new Comparator<File>() {
            public int compare(File a, File b) { return a.getName().compareTo(b.getName()); }
        });

        PartImportManager importManager = sim.get(PartImportManager.class);
        int imported = 0;
        for (File file : files) {
            if (!file.isFile() || !file.getName().toLowerCase().endsWith(".step")) continue;
            String stableName = file.getName().substring(0, file.getName().lastIndexOf('.'));
            sim.println("[H100 REV6] Importing " + stableName);
            Collection<GeometryPart> before = new ArrayList<GeometryPart>(
                sim.get(SimulationPartManager.class).getParts()
            );
            importManager.importCadPart(
                file.getAbsolutePath(),
                "SharpEdges",
                15.0,
                2,
                true,
                1.0E-5,
                true,
                false,
                false,
                false,
                false,
                NeoProperty.fromString("{'STEP': 0, 'NX': 0, 'CATIAV5': 0, 'SE': 0, 'JT': 0}")
            );
            // Rename the newly created geometry part from its stable STEP filename.
            for (GeometryPart part : sim.get(SimulationPartManager.class).getParts()) {
                if (!before.contains(part)) {
                    part.setPresentationName(stableName);
                }
            }
            imported++;
        }
        sim.println("[H100 REV6] STEP files imported: " + imported);
        sim.println("[H100 REV6] Review imported CAD parts and verify presentation names before meshing.");
    }
}
