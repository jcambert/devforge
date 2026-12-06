import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.jar.*;
import java.util.stream.*;

/** Read actual plugin archives; never fabricate versions from the requested list. */
public class PluginInventory {
    static Map<String,String> readList(Path p) throws IOException {
        Map<String,String> result = new TreeMap<>();
        for (String line : Files.readAllLines(p)) {
            line = line.strip();
            if (line.isEmpty() || line.startsWith("#")) continue;
            String[] parts = line.split(":", 2);
            if (!parts[0].matches("[A-Za-z0-9_.-]+") || (parts.length == 2 && parts[1].isBlank()))
                throw new IOException("Invalid plugin reference: " + line);
            if (result.putIfAbsent(parts[0], parts.length == 2 ? parts[1] : "") != null)
                throw new IOException("Duplicate plugin: " + parts[0]);
        }
        return result;
    }
    public static void main(String[] args) throws IOException {
        if (args.length < 2 || args.length > 3) throw new IllegalArgumentException("plugin directory, requested list, optional lock");
        Map<String,String> actual = new TreeMap<>();
        try (Stream<Path> paths = Files.list(Path.of(args[0]))) {
            for (Path file : paths.filter(p -> p.toString().endsWith(".jpi") || p.toString().endsWith(".hpi")).toList()) {
                try (JarFile jar = new JarFile(file.toFile())) {
                    Manifest manifest = jar.getManifest();
                    if (manifest == null) throw new IOException("Missing manifest: " + file.getFileName());
                    var a = manifest.getMainAttributes();
                    String id = a.getValue("Short-Name"), version = a.getValue("Plugin-Version");
                    if (id == null || version == null || id.isBlank() || version.isBlank())
                        throw new IOException("Missing plugin metadata: " + file.getFileName());
                    if (actual.putIfAbsent(id, version) != null) throw new IOException("Duplicate archive: " + id);
                }
            }
        }
        for (var entry : readList(Path.of(args[1])).entrySet()) {
            String resolved = actual.get(entry.getKey());
            if (resolved == null || (!entry.getValue().isEmpty() && !entry.getValue().equals(resolved)))
                throw new IOException("Requested plugin missing or version mismatch: " + entry.getKey());
        }
        if (args.length == 3 && !actual.equals(readList(Path.of(args[2]))))
            throw new IOException("Resolved plugin set differs from lock; regenerate/review the lock explicitly");
        actual.forEach((id, version) -> System.out.println(id + ":" + version));
    }
}
