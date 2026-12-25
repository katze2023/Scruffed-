// Checks every Unity call the game makes against the real thing: names, parameters, access and members that are on their way out.
//
// Unity publishes the C# side of its engine for reference. This tool only reads those files, in memory, and lets the compiler
// look up what our code uses. Nothing of Unity's is built, copied or kept in this repository. Get the sources first:
//
//   git clone --depth 1 --branch 6000.3.9f1 https://github.com/Unity-Technologies/UnityCsReference unitycsreference
//   git clone --depth 1 --branch 1.17.0 https://github.com/Unity-Technologies/InputSystem inputsystem
//   git clone --depth 1 --filter=blob:none --sparse --branch 6000.3/staging https://github.com/Unity-Technologies/Graphics graphics
//   git -C graphics sparse-checkout set Packages/com.unity.render-pipelines.core/Runtime Packages/com.unity.render-pipelines.universal/Runtime
//
// Then run, from the root of this repository:  dotnet run --project tools/test/ApiCheck -- <folder with the three clones>
using System.Xml.Linq;
using Microsoft.CodeAnalysis;
using Microsoft.CodeAnalysis.CSharp;

string unity = args[0], game = Path.GetFullPath(args.Length > 1 ? args[1] : "Assets/Scruffed");
string packs = Path.Combine(Path.GetDirectoryName(typeof(object).Assembly.Location), "../../../packs/NETStandard.Library.Ref/2.1.0/ref/netstandard2.1");
MetadataReference[] system = Directory.GetFiles(packs, "*.dll").Select(f => (MetadataReference)MetadataReference.CreateFromFile(f)).ToArray();

// What the editor defines on Windows
var releases = new[] { ("5", 3, 6), ("2017", 1, 4), ("2018", 1, 4), ("2019", 1, 4), ("2020", 1, 3), ("2021", 1, 3), ("2022", 1, 3), ("2023", 1, 3), ("6000", 0, 3) };
string[] defines = releases.SelectMany(r => Enumerable.Range(r.Item2, r.Item3 - r.Item2 + 1).Select(n => $"UNITY_{r.Item1}_{n}_OR_NEWER"))
    .Concat(new[] { "UNITY_6000_3", "UNITY_EDITOR", "UNITY_EDITOR_WIN", "UNITY_EDITOR_64", "UNITY_STANDALONE", "UNITY_STANDALONE_WIN", "UNITY_64", "DEBUG", "ENABLE_PHYSICS", "ENABLE_AUDIO" }).ToArray();

CSharpCompilation Bind(string name, IEnumerable<string> files, IEnumerable<string> symbols, LanguageVersion version, params CSharpCompilation[] uses)
{
    var options = new CSharpParseOptions(version, DocumentationMode.None, SourceCodeKind.Regular, symbols);
    var trees = files.AsParallel().AsOrdered().Where(File.Exists).Select(f => CSharpSyntaxTree.ParseText(File.ReadAllText(f), options, f)).ToArray();
    Console.WriteLine($"{name}: {trees.Length} files");
    return CSharpCompilation.Create(name, trees, system.Concat(uses.Select(u => u.ToMetadataReference())), new CSharpCompilationOptions(OutputKind.DynamicallyLinkedLibrary, allowUnsafe: true));
}

CSharpCompilation Project(string name, params CSharpCompilation[] uses)
{
    string folder = Path.Combine(unity, "unitycsreference/Projects/CSharp");
    XDocument x = XDocument.Load(Path.Combine(folder, name + ".csproj"));
    var files = x.Descendants("Compile").Select(c => Path.GetFullPath(Path.Combine(folder, c.Attribute("Include").Value.Replace('\\', '/'))));
    return Bind(name, files, x.Descendants("DefineConstants").First().Value.Split(';'), LanguageVersion.CSharp10, uses);
}

IEnumerable<string> Folder(string path, bool deep = true) => Directory.GetFiles(path, "*.cs", deep ? SearchOption.AllDirectories : SearchOption.TopDirectoryOnly);

CSharpCompilation engine = Project("UnityEngine"), editor = Project("UnityEditor", engine);
string packages = Path.Combine(unity, "graphics/Packages/com.unity.render-pipelines.");
CSharpCompilation input = Bind("Unity.InputSystem", Folder(Path.Combine(unity, "inputsystem/Packages/com.unity.inputsystem/InputSystem")), defines, LanguageVersion.CSharp9, engine, editor);
CSharpCompilation core = Bind("Unity.RenderPipelines.Core.Runtime", Folder(packages + "core/Runtime"), defines, LanguageVersion.CSharp9, engine, editor);
CSharpCompilation universal = Bind("Unity.RenderPipelines.Universal.Runtime", Folder(packages + "universal/Runtime"), defines, LanguageVersion.CSharp9, engine, editor, core);

CSharpCompilation scripts = Bind("Assembly-CSharp", Folder(game + "/Scripts"), defines.Append("ENABLE_LEGACY_INPUT_MANAGER"), LanguageVersion.CSharp9, engine);
CSharpCompilation[] ours =
{
    scripts,
    Bind("Assembly-CSharp (Input System)", Folder(game + "/Scripts"), defines.Append("ENABLE_INPUT_SYSTEM"), LanguageVersion.CSharp9, engine, input),
    Bind("Assembly-CSharp-Editor", Folder(game + "/Editor", false), defines, LanguageVersion.CSharp9, engine, editor, scripts),
    Bind("Scruffed.Urp.Editor", Folder(game + "/Editor/Urp"), defines, LanguageVersion.CSharp9, engine, editor, core, universal),
};

string[] normal = { "CS0649", "CS0169", "CS0414" };   // Unity fills these fields in the inspector
int errors = 0;
foreach (CSharpCompilation c in ours)
    foreach (Diagnostic d in c.GetDiagnostics().Where(d => d.Severity >= DiagnosticSeverity.Warning && !normal.Contains(d.Id)))
    {
        if (d.Severity == DiagnosticSeverity.Error) errors++;
        var at = d.Location.GetLineSpan();
        Console.WriteLine($"{d.Severity} {d.Id} {Path.GetFileName(at.Path)}:{at.StartLinePosition.Line + 1} {d.GetMessage()}");
    }
Console.WriteLine(errors == 0 ? "Every call exists in Unity." : errors + " errors");
return errors == 0 ? 0 : 1;
