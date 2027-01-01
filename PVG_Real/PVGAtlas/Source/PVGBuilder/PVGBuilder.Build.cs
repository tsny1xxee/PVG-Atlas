using UnrealBuildTool;
public class PVGBuilder : ModuleRules
{
 public PVGBuilder(ReadOnlyTargetRules target) : base(target)
 {
   PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
   PublicDependencyModuleNames.AddRange(new string[]{"Core","CoreUObject","Engine","MeshDescription","StaticMeshDescription","AssetRegistry","UnrealEd","PVGAtlas","RawMesh","EditorScriptingUtilities","RenderCore"});
 }
}
