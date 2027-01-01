using UnrealBuildTool;
public class PVGAtlasTarget : TargetRules {
 public PVGAtlasTarget(TargetInfo target) : base(target) {
  Type = TargetType.Game;
  DefaultBuildSettings = BuildSettingsVersion.Latest;
  IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
  ExtraModuleNames.Add("PVGAtlas");
 }
}
