import com.google.gson.Gson
import com.google.gson.GsonBuilder
import com.neuronrobotics.bowlerstudio.scripting.ScriptingEngine
import com.neuronrobotics.bowlerstudio.vitamins.Vitamins
import eu.mihosoft.vrl.v3d.CSG
import eu.mihosoft.vrl.v3d.STL
import eu.mihosoft.vrl.v3d.parametrics.CSGDatabaseInstance
import eu.mihosoft.vrl.v3d.parametrics.StringParameter
import java.security.MessageDigest
import java.time.Instant
import java.util.concurrent.ConcurrentHashMap
import java.util.zip.GZIPOutputStream

File root = new File(args[0]).canonicalFile
File gitCache = new File(args[1]).canonicalFile
File output = new File(root, 'documentation/meshes')
output.mkdirs()
Gson gson = new GsonBuilder().disableHtmlEscaping().create()
Map catalogs = [:]
new File(root, 'json').listFiles().findAll { it.name.endsWith('.json') }.sort { it.name }.each { file ->
    catalogs[file.name[0..-6]] = gson.fromJson(file.text, Map)
}
def configuration = { String type, String size ->
    if (!catalogs.containsKey(type)) throw new IllegalArgumentException("Unknown vitamin type ${type}")
    String actual = size == null ? catalogs[type].keySet().find { it != 'meta' } : size
    if (!catalogs[type].containsKey(actual)) throw new IllegalArgumentException("Unknown vitamin size ${type}/${actual}")
    Map result = [:]
    catalogs[type][actual].each { key, value ->
        try { result[key] = Double.parseDouble(value.toString()) }
        catch (NumberFormatException ignored) { result[key] = value }
    }
    return new ConcurrentHashMap<String, Object>(result)
}
def localFile = { String remote, String file ->
    URI uri = new URI(remote)
    if (!(uri.scheme in ['https', 'http']) || !(uri.host in ['github.com', 'gist.github.com'])) {
        throw new IllegalArgumentException("Unsupported CAD repository URL ${remote}")
    }
    String repo = uri.path.replaceFirst('^/', '').replaceFirst('\\.git$', '')
    File result = new File(new File(new File(gitCache, uri.host), repo), file)
    if (!result.isFile()) throw new FileNotFoundException("Missing local CAD asset ${result}")
    return result
}
CSG.setDefaultOptType(CSG.OptType.Manifold3d)
assert CSG.getDefaultOptionType() == CSG.OptType.Manifold3d
Vitamins.metaClass.'static'.listVitaminSizes = { String type -> new ArrayList<String>(catalogs[type].keySet().findAll { it != 'meta' }) }
Vitamins.metaClass.'static'.getConfiguration = configuration
Vitamins.metaClass.'static'.getConfigurationRW = configuration
Vitamins.metaClass.'static'.getMeta = { String type -> configuration(type, 'meta') }
ScriptingEngine.metaClass.'static'.fileFromGit = { String remote, String file -> localFile(remote, file) }
ScriptingEngine.metaClass.'static'.fileFromGit = { String remote, String branch, String file -> localFile(remote, file) }
Map<String, CSG> nestedCache = [:]
Closure<CSG> generate
generate = { CSGDatabaseInstance db, String type, String size ->
    String key = "${type}/${size}"
    if (nestedCache.containsKey(key)) return nestedCache[key].clone()
    Map meta = catalogs[type].meta
    StringParameter selected = new StringParameter(db, type+' Default', size, Vitamins.listVitaminSizes(type))
    selected.setString(size)
    File script = localFile(meta.scriptGit.toString(), meta.scriptFile.toString())
    Object result = ScriptingEngine.inlineFileScriptRun(db, script, [size] as ArrayList)
    if (!(result instanceof CSG) || result.polygons.isEmpty()) {
        throw new IllegalStateException("${key} did not return nonempty CSG geometry")
    }
    nestedCache[key] = result
    return result.clone()
}
Vitamins.metaClass.'static'.get = { CSGDatabaseInstance db, String type, String size -> generate(db, type, size) }
Vitamins.metaClass.'static'.get = { CSGDatabaseInstance db, File file -> STL.file(file.toPath()) }
ScriptingEngine.metaClass.'static'.gitScriptRun = { CSGDatabaseInstance db, String remote, String file, ArrayList supplied ->
    ScriptingEngine.inlineFileScriptRun(db, localFile(remote, file), supplied)
}
List types = args.length > 2 ? args[2..-1] : catalogs.keySet().sort()
List results = []
for (String type : types) {
    File recipeFile = new File(root, "documentation/recipes/${type}.json")
    Map recipe = gson.fromJson(recipeFile.text, Map)
    Map meta = catalogs[type].meta
    File script = localFile(meta.scriptGit.toString(), meta.scriptFile.toString())
    long started = System.currentTimeMillis()
    println "EXPORT START ${type}/${recipe.size}"
    try {
        nestedCache.clear()
        CSGDatabaseInstance db = new CSGDatabaseInstance(new File(root, "documentation/.build/${type}-parameters.json"))
        CSG model = generate(db, type, recipe.size.toString())
        Map bounds = [minX:model.minX, maxX:model.maxX, minY:model.minY, maxY:model.maxY, minZ:model.minZ, maxZ:model.maxZ]
        assert bounds.values().every { Double.isFinite(it) }
        assert model.totalX > 0 && model.totalY > 0 && model.totalZ > 0
        List polygons = model.polygons.collect { p -> p.vertices.collect { v -> [v.pos.x, v.pos.y, v.pos.z] } }
        Map mesh = [type:type, size:recipe.size, bounds:bounds, polygons:polygons,
                    scriptGit:meta.scriptGit, scriptFile:meta.scriptFile,
                    sourceSha256:MessageDigest.getInstance('SHA-256').digest(script.bytes).encodeHex().toString(),
                    generatedAt:Instant.now().toString()]
        File target = new File(output, type+'.json.gz')
        target.withOutputStream { stream ->
            GZIPOutputStream compressed = new GZIPOutputStream(stream)
            compressed.write(gson.toJson(mesh).getBytes('UTF-8'))
            compressed.finish()
        }
        Map success = [type:type, size:recipe.size, status:'generated', polygons:polygons.size(), bounds:bounds,
                       elapsedMs:System.currentTimeMillis()-started]
        results.add(success)
        println "EXPORT OK ${gson.toJson(success)}"
    } catch (Throwable failure) {
        Map error = [type:type, size:recipe.size, status:'failed', error:failure.toString()]
        results.add(error)
        println "EXPORT FAILED ${gson.toJson(error)}"
        failure.printStackTrace()
    }
    new File(root, 'documentation/.build/export-results.json').text = gson.toJson(results)
}
println "EXPORT COMPLETE ${results.count { it.status == 'generated' }}/${results.size()}"
if (results.any { it.status == 'failed' }) System.exit(1)
