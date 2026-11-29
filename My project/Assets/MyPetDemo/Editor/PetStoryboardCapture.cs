using System;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

namespace MyPetDemo.Editor {
public static class PetStoryboardCapture {
    static readonly string[] Names = {"01_welcome_walk", "02a_name_look", "02b_hand_look", "03_touch_sit", "04a_jump", "04b_stop_stand", "05_sound_alert", "06a_rest_awake", "06b_sleep", "alt_jump_25", "alt_jump_45", "alt_alert", "alt_sleep"};
    static readonly int[] Ids = {4,25,25,11,6,1,8,2,12,6,6,7,12};
    static readonly float[] Times = {.30f,2.4f,5.4f,3.5f,.35f,.5f,1.8f,5.3f,8.4f,.25f,.45f,.8f,7.5f};
    public static void Run() {
        string output=Path.GetFullPath(Path.Combine(Application.dataPath,"../../output/storyboard-cat"));
        Directory.CreateDirectory(output);
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene,NewSceneMode.Single);
        var prefab=AssetDatabase.LoadAssetAtPath<GameObject>("Assets/MyPetDemo/MyPetCatTextured.prefab");
        var clips=AssetDatabase.LoadAllAssetsAtPath("Assets/MyPetDemo/MyPet_Cat_Expanded_Actions.fbx").OfType<AnimationClip>().Where(c=>!c.name.StartsWith("__preview__")).ToArray();
        var camera=new GameObject("Capture Camera").AddComponent<Camera>();
        camera.orthographic=true; camera.clearFlags=CameraClearFlags.SolidColor;
        camera.nearClipPlane=.01f;camera.farClipPlane=100;
        var rt=new RenderTexture(1600,1400,24,RenderTextureFormat.ARGB32);rt.antiAliasing=4;camera.targetTexture=rt;
        var objects=new GameObject[Names.Length]; var bounds=new Bounds[Names.Length];
        float maxExtent=0;
        var rotation=Quaternion.LookRotation(new Vector3(5.8f,-1.1f,3.8f),Vector3.up);
        for(int i=0;i<Names.Length;i++) {
            var cat=UnityEngine.Object.Instantiate(prefab);cat.name=Names[i];objects[i]=cat;
            var anim=cat.GetComponent<Animator>();if(anim)anim.applyRootMotion=false;
            var clip=clips.First(c=>c.name.StartsWith("MyPet_"+Ids[i].ToString("00")+"_"));
            clip.SampleAnimation(cat,Times[i]);
            cat.transform.position=Vector3.zero;
            bool first=true;Bounds b=new Bounds();
            foreach(var skin in cat.GetComponentsInChildren<SkinnedMeshRenderer>()) {
                var mesh=new Mesh();skin.BakeMesh(mesh);
                Debug.Log("SKIN_INFO "+skin.name+" scale="+skin.transform.lossyScale+" baked="+mesh.bounds+" renderer="+skin.bounds);
                foreach(var v in mesh.vertices) {var p=skin.transform.TransformPoint(Vector3.Scale(v,new Vector3(1/skin.transform.lossyScale.x,1/skin.transform.lossyScale.y,1/skin.transform.lossyScale.z)));if(first){b=new Bounds(p,Vector3.zero);first=false;}else b.Encapsulate(p);}
                UnityEngine.Object.DestroyImmediate(mesh);
            }
            bounds[i]=b;
            var inv=Quaternion.Inverse(rotation);Vector3 lo=Vector3.one*float.PositiveInfinity,hi=Vector3.one*float.NegativeInfinity;
            for(int n=0;n<8;n++){var p=inv*(b.center+Vector3.Scale(b.extents,new Vector3((n&1)==0?-1:1,(n&2)==0?-1:1,(n&4)==0?-1:1)));lo=Vector3.Min(lo,p);hi=Vector3.Max(hi,p);}
            maxExtent=Mathf.Max(maxExtent,(hi.y-lo.y)*.5f,(hi.x-lo.x)*.5f/(1600f/1400f));
            Debug.Log("CAPTURE_POSE "+Names[i]+" clip="+clip.name+" time="+Times[i]+" bounds="+b);
            cat.SetActive(false);
        }
        camera.orthographicSize=maxExtent*1.22f;
        for(int i=0;i<Names.Length;i++) {
            objects[i].SetActive(true);camera.transform.rotation=rotation;
            camera.transform.position=bounds[i].center-rotation*Vector3.forward*8;
            foreach(bool transparent in new[]{true,false}) {
                camera.backgroundColor=transparent?Color.clear:Color.black;camera.Render();
                RenderTexture.active=rt;var image=new Texture2D(1600,1400,TextureFormat.RGBA32,false);image.ReadPixels(new Rect(0,0,1600,1400),0,0);image.Apply();
                File.WriteAllBytes(Path.Combine(output,Names[i]+(transparent?"_transparent.png":"_black.png")),image.EncodeToPNG());UnityEngine.Object.DestroyImmediate(image);
            }
            objects[i].SetActive(false);
        }
        RenderTexture.active=null;camera.targetTexture=null;rt.Release();
        File.WriteAllText(Path.Combine(output,"capture-notes.txt"),"Unity 2022.3 Demo asset pose captures. In-place sampled animation frames, not live hardware verification. Full-body orthographic framing.\n"+string.Join("\n",Names.Select((n,i)=>n+" | action "+Ids[i]+" | seconds "+Times[i])));
        Debug.Log("STORYBOARD_CAPTURE_DONE "+output);
    }
}}
