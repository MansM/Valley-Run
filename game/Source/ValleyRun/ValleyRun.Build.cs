using UnrealBuildTool;
public class ValleyRun : ModuleRules
{
	public ValleyRun(ReadOnlyTargetRules Target) : base(Target)
	{
		PCHUsage = PCHUsageMode.UseExplicitOrSharedPCHs;
		PublicDependencyModuleNames.AddRange(new string[] { "Core", "CoreUObject", "Engine", "InputCore", "EnhancedInput", "Json", "RenderCore", "RHI", "Slate", "SlateCore", "ApplicationCore", "ProceduralMeshComponent" });
		PublicIncludePaths.Add(ModuleDirectory);
	}
}
