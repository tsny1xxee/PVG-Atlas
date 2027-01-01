using UnrealBuildTool;
public class PVGAtlas : ModuleRules
{
 public PVGAtlas(ReadOnlyTargetRules target) : base(target)
 {
   PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
   PublicDependencyModuleNames.AddRange(new string[]{"Core","CoreUObject","Engine","ApplicationCore","InputCore","Slate","SlateCore","RenderCore","ImageCore","ImageWrapper","Json","Projects"});
 }
}
