using UnrealBuildTool;
public class PVGAtlasEditorTarget : TargetRules {
 public PVGAtlasEditorTarget(TargetInfo target) : base(target) {
  Type = TargetType.Editor;
  DefaultBuildSettings = BuildSettingsVersion.Latest;
  IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
  ExtraModuleNames.Add("PVGAtlas");
  ExtraModuleNames.Add("PVGBuilder");
 }
}
