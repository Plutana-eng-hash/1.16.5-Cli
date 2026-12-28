package main

import (
	"archive/zip"
	"bufio"
	"crypto/sha1"
	"crypto/md5"
	"encoding/hex"
	"encoding/base64"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"runtime"
	"strconv"
	"strings"
	"sync"
	"time"
)

type Rule struct { Action string `json:"action"`; OS struct { Name string `json:"name"` } `json:"os"` }
type Artifact struct { Path string `json:"path"`; URL string `json:"url"`; SHA1 string `json:"sha1"`; Size int64 `json:"size"` }
type LibraryDownloads struct { Artifact Artifact `json:"artifact"`; Classifiers map[string]Artifact `json:"classifiers"` }
type Library struct { Name string `json:"name"`; URL string `json:"url"`; Rules []Rule `json:"rules"`; Natives map[string]string `json:"natives"`; Downloads LibraryDownloads `json:"downloads"`; Extract struct { Exclude []string `json:"exclude"` } `json:"extract"` }
type AssetIndex struct { ID string `json:"id"`; URL string `json:"url"`; SHA1 string `json:"sha1"`; Size int64 `json:"size"`; Objects map[string]struct{ Hash string `json:"hash"`; Size int64 `json:"size"` } `json:"objects"` }
type Version struct { ID string `json:"id"`; MainClass string `json:"mainClass"`; Assets string `json:"assets"`; AssetIndex AssetIndex `json:"assetIndex"`; Libraries []Library `json:"libraries"`; Arguments struct { Game []json.RawMessage `json:"game"`; JVM []json.RawMessage `json:"jvm"` } `json:"arguments"`; MinecraftArguments string `json:"minecraftArguments"`; Type string `json:"type"` }

var client = &http.Client{Timeout: 0, Transport: &http.Transport{MaxIdleConns: 64, MaxIdleConnsPerHost: 16, MaxConnsPerHost: 16, IdleConnTimeout: 90 * time.Second, ForceAttemptHTTP2: true}}
var progressMu sync.Mutex
func emitFileProgress(status, name string, done, total int64) {
    encoded := base64.RawURLEncoding.EncodeToString([]byte(name))
    progressMu.Lock()
    fmt.Printf("PLUTANA_FILE|%s|%s|%d|%d\n", status, encoded, done, total)
    progressMu.Unlock()
}
type downloadItem struct { url, path, hash string; size int64 }
type verifiedFile struct { Hash string `json:"hash"`; Size int64 `json:"size"`; ModTime int64 `json:"modTime"` }
type verificationCache struct { mu sync.RWMutex; files map[string]verifiedFile; path string }
var verifiedCache = &verificationCache{files: make(map[string]verifiedFile)}
func loadVerificationCache(mc string) {
	verifiedCache.mu.Lock(); defer verifiedCache.mu.Unlock()
	verifiedCache.path = filepath.Join(mc, ".plutana-verified-files.json")
	verifiedCache.files = make(map[string]verifiedFile)
	data, err := os.ReadFile(verifiedCache.path); if err != nil { return }
	var entries map[string]verifiedFile
	if json.Unmarshal(data, &entries) == nil && entries != nil { verifiedCache.files = entries }
}
func cachedVerified(path, hash string, expectedSize int64) bool {
	if hash == "" { return false }
	st, err := os.Stat(path); if err != nil || !st.Mode().IsRegular() || st.Size() == 0 { return false }
	if expectedSize > 0 && st.Size() != expectedSize { return false }
	verifiedCache.mu.RLock(); entry, ok := verifiedCache.files[filepath.Clean(path)]; verifiedCache.mu.RUnlock()
	return ok && strings.EqualFold(entry.Hash, hash) && entry.Size == st.Size() && entry.ModTime == st.ModTime().UnixNano()
}
func rememberVerified(path, hash string) {
	if hash == "" { return }
	st, err := os.Stat(path); if err != nil { return }
	verifiedCache.mu.Lock(); verifiedCache.files[filepath.Clean(path)] = verifiedFile{Hash: strings.ToLower(hash), Size: st.Size(), ModTime: st.ModTime().UnixNano()}; verifiedCache.mu.Unlock()
}
func saveVerificationCache() error {
	verifiedCache.mu.RLock()
	data, err := json.Marshal(verifiedCache.files); path := verifiedCache.path
	verifiedCache.mu.RUnlock()
	if err != nil || path == "" { return err }
	tmp := path + ".tmp"
	if err = os.WriteFile(tmp, data, 0644); err != nil { return err }
	return os.Rename(tmp, path)
}
func parallelDownloads(items []downloadItem, limit int) error {
	if len(items) == 0 { return nil }
	if limit < 1 { limit = 1 }; if limit > 8 { limit = 8 }
	type job struct { index int; item downloadItem }
	jobs := make(chan job); errs := make([]error, len(items)); var wg sync.WaitGroup
	workers := limit; if workers > len(items) { workers = len(items) }
	for w := 0; w < workers; w++ { wg.Add(1); go func() { defer wg.Done(); for j := range jobs { errs[j.index] = downloadWithMetadata(j.item.url, j.item.path, j.item.hash, j.item.size) } }() }
	for i, item := range items { jobs <- job{i, item} }; close(jobs); wg.Wait()
	for _, err := range errs { if err != nil { return err } }; return nil
}
func get(url string) (*http.Response,error) { req,_:=http.NewRequest("GET",url,nil); req.Header.Set("User-Agent","PlutanaLauncher/1.0"); return client.Do(req) }
func renderProgress(name string, done, total int64) {
	const width = 28
	pct, filled := 0, 0
	if total > 0 { pct = int(done*100/total); if pct > 100 { pct = 100 }; filled = int(done*width/total); if filled > width { filled = width } }
	bar := strings.Repeat("=", filled) + strings.Repeat("-", width-filled)
	if total > 0 { fmt.Printf("\r  [%s] %3d%%  %s / %s  %s", bar, pct, humanBytes(done), humanBytes(total), name) } else { fmt.Printf("\r  [%s] %s  %s", bar, humanBytes(done), name) }
}
func humanBytes(n int64) string { if n < 1024*1024 { return fmt.Sprintf("%.0f KB", float64(n)/1024) }; return fmt.Sprintf("%.1f MB", float64(n)/(1024*1024)) }
func download(url, path, hash string) error { return downloadWithMetadata(url, path, hash, 0) }
func downloadWithMetadata(url, path, hash string, expectedSize int64) (retErr error) {
	name := filepath.ToSlash(path)
	if cachedVerified(path, hash, expectedSize) { return nil }
	emitFileProgress("start", name, 0, expectedSize)
	defer func(){ if retErr != nil { emitFileProgress("failed", name, 0, 0) } }()
	if url == "" { return errors.New("download URL missing") }
	if st, e := os.Stat(path); e == nil && st.Size() > 0 {
		if expectedSize > 0 && st.Size() != expectedSize { /* repair below */ } else if hash == "" { return nil } else if validHash(path, hash) { rememberVerified(path, hash); return nil }
	}
	if err := os.MkdirAll(filepath.Dir(path), 0755); err != nil { return err }
	tmp := path + ".part"; var lastErr error
	for attempt := 1; attempt <= 3; attempt++ {
		resp, e := get(url)
		if e != nil { lastErr = e } else if resp.StatusCode != http.StatusOK { lastErr = fmt.Errorf("HTTP %s downloading %s", resp.Status, filepath.Base(path)); resp.Body.Close() } else {
			f, ce := os.Create(tmp); if ce != nil { resp.Body.Close(); return ce }
			buf := make([]byte, 256*1024); var done int64; lastProgress := time.Now(); lastErr = nil
			for { n, re := resp.Body.Read(buf); if n > 0 { wn, we := f.Write(buf[:n]); done += int64(wn); if time.Since(lastProgress) >= 350*time.Millisecond { emitFileProgress("progress", name, done, resp.ContentLength); lastProgress = time.Now() }; if we != nil { lastErr = we; break }; if wn != n { lastErr = io.ErrShortWrite; break } }; if re == io.EOF { break }; if re != nil { lastErr = re; break } }
			resp.Body.Close(); if ce = f.Close(); lastErr == nil && ce != nil { lastErr = ce }
			if lastErr == nil && expectedSize > 0 && done != expectedSize { lastErr = fmt.Errorf("size verification failed for %s: got %d bytes, expected %d", filepath.Base(path), done, expectedSize) }; if lastErr == nil && hash != "" && !validHash(tmp, hash) { lastErr = fmt.Errorf("SHA-1 verification failed: %s (attempt %d/3)", filepath.Base(path), attempt) }
			if lastErr == nil { emitFileProgress("progress", name, done, resp.ContentLength); if e = os.Rename(tmp, path); e != nil { return e }; emitFileProgress("done", name, done, done); rememberVerified(path, hash); return nil }
			os.Remove(tmp)
		}
		if attempt < 3 { time.Sleep(time.Duration(attempt) * 350 * time.Millisecond) }
	}
	if lastErr == nil { lastErr = errors.New("download failed after 3 attempts") }; return lastErr
}
func validHash(path,want string)bool{ f,e:=os.Open(path);if e!=nil{return false};defer f.Close();h:=sha1.New();io.Copy(h,f);return strings.EqualFold(hex.EncodeToString(h.Sum(nil)),want) }
func allowed(rules []Rule)bool{if len(rules)==0{return true};ok:=false;for _,r:=range rules{match:=r.OS.Name==""||r.OS.Name=="windows";if match&&r.Action=="allow"{ok=true};if match&&r.Action=="disallow"{ok=false}};return ok}
func rootDir()string{if p:=os.Getenv("PLUTANA_ROOT_DIR");p!=""{return p};p,e:=os.Executable();if e!=nil{return "."};return filepath.Dir(p)}
func readVersion(dir string)(Version,string,error){var v Version; files,_:=filepath.Glob(filepath.Join(dir,"*.json"));if len(files)==0{return v,"",errors.New("No version JSON found beside launcher.")};if len(files)>1{return v,"",errors.New("More than one JSON found. Keep only the JSON matching your client JAR.")};b,e:=os.ReadFile(files[0]);if e!=nil{return v,"",e};e=json.Unmarshal(b,&v);if e!=nil{return v,"",e};if v.ID==""||v.MainClass==""{return v,"",errors.New("Version JSON is missing id or mainClass.")};jar:=filepath.Join(dir,v.ID+".jar");if _,e=os.Stat(jar);e!=nil{return v,"",fmt.Errorf("Matching client JAR not found: %s",filepath.Base(jar))};return v,jar,nil}
func artifactPath(a Artifact,libRoot string)string{p:=a.Path;if p==""{return ""};return filepath.Join(libRoot,filepath.FromSlash(p))}
func mavenURL(name,base string)string{parts:=strings.Split(name,":");if len(parts)<3{return ""};g:=strings.ReplaceAll(parts[0],".","/");artifact:=parts[1];ver:=parts[2];classifier:="";if len(parts)>3{classifier="-"+parts[3]};ext:="jar";if i:=strings.Index(ver,"@");i>=0{ext=ver[i+1:];ver=ver[:i]};return strings.TrimRight(base,"/")+"/"+g+"/"+artifact+"/"+ver+"/"+artifact+"-"+ver+classifier+"."+ext}
func extractNatives(src,dst string)error{z,e:=zip.OpenReader(src);if e!=nil{return e};defer z.Close();for _,f:=range z.File{n:=filepath.ToSlash(f.Name);if strings.HasPrefix(n,"META-INF/")||strings.HasSuffix(n,"/") {continue};if strings.Contains(n,".."){continue};out:=filepath.Join(dst,filepath.FromSlash(n));os.MkdirAll(filepath.Dir(out),0755);in,e:=f.Open();if e!=nil{return e};o,e:=os.Create(out);if e!=nil{in.Close();return e};_,e=io.Copy(o,in);o.Close();in.Close();if e!=nil{return e}};return nil}
func ensureAssets(v Version,mc string)error{
	idx:=v.AssetIndex
	if idx.URL=="" { idx.ID=v.Assets;idx.URL="https://launchermeta.mojang.com/v1/packages/"+idx.ID+"/legacy.json" }
	if idx.ID==""{idx.ID=v.Assets};if idx.ID==""{return errors.New("Asset index is missing from version JSON")}
	indexPath:=filepath.Join(mc,"assets","indexes",idx.ID+".json")
	if !cachedVerified(indexPath, idx.SHA1, idx.Size) { if e:=downloadWithMetadata(idx.URL,indexPath,idx.SHA1,idx.Size); e!=nil{return e} }
	data,e:=os.ReadFile(indexPath);if e!=nil{return e};var parsed AssetIndex;if e=json.Unmarshal(data,&parsed);e!=nil{return e}
    items := make([]downloadItem, 0, len(parsed.Objects))
    for _, o := range parsed.Objects {
        if len(o.Hash)<2 { continue }
        p:=filepath.Join(mc,"assets","objects",o.Hash[:2],o.Hash)
        u:="https://resources.download.minecraft.net/"+o.Hash[:2]+"/"+o.Hash
        items=append(items, downloadItem{url:u, path:p, hash:o.Hash, size:o.Size})
    }
    if e=parallelDownloads(items, 8); e!=nil { return e }
	return nil
}
func setupLibraries(v Version,mc,jar string)(string,string,error){
    libRoot:=filepath.Join(mc,"libraries")
    nativeDir:=filepath.Join(mc,"natives")
    os.MkdirAll(nativeDir,0755)
    cp:=[]string{jar}
    items:=make([]downloadItem,0,len(v.Libraries)*2)
    nativeFiles:=make([]string,0)
    for _,l:=range v.Libraries {
        if !allowed(l.Rules) { continue }
        a:=l.Downloads.Artifact
        if a.Path=="" {
            parts:=strings.Split(l.Name,":")
            if len(parts)<3 { return "","",fmt.Errorf("invalid library coordinate: %s",l.Name) }
            a.Path=filepath.ToSlash(filepath.Join(strings.ReplaceAll(parts[0],".","/"),parts[1],parts[2],parts[1]+"-"+parts[2]+".jar"))
            a.URL=mavenURL(l.Name,l.URL)
            if a.URL=="" { a.URL=mavenURL(l.Name,"https://libraries.minecraft.net") }
            if a.URL=="" { a.URL=mavenURL(l.Name,"https://repo.maven.apache.org/maven2") }
        }
        if a.Path!="" {
            p:=artifactPath(a,libRoot)
            items=append(items,downloadItem{url:a.URL,path:p,hash:a.SHA1,size:a.Size})
            cp=append(cp,p)
        }
        if l.Natives!=nil {
            classifier:=strings.ReplaceAll(l.Natives["windows"],"${arch}","64")
            na,ok:=l.Downloads.Classifiers[classifier]
            if ok {
                p:=artifactPath(na,libRoot)
                items=append(items,downloadItem{url:na.URL,path:p,hash:na.SHA1,size:na.Size})
                nativeFiles=append(nativeFiles,p)
            }
        }
    }
    if e:=parallelDownloads(items,6);e!=nil{return "","",e}
    for _,p:=range nativeFiles { if e:=extractNatives(p,nativeDir);e!=nil{return "","",e} }
    return strings.Join(cp,string(os.PathListSeparator)),nativeDir,nil
}
func rawArgs(raw []json.RawMessage)[]string{out:=[]string{};for _,r:=range raw{var s string;if json.Unmarshal(r,&s)==nil{out=append(out,s);continue};var obj struct{Rules []Rule `json:"rules"`;Value json.RawMessage `json:"value"`};if json.Unmarshal(r,&obj)==nil&&allowed(obj.Rules){var one string;if json.Unmarshal(obj.Value,&one)==nil{out=append(out,one)}else{var many []string;if json.Unmarshal(obj.Value,&many)==nil{out=append(out,many...)}}}};return out}
func offlineUUID(username string) string {
	sum := md5.Sum([]byte("OfflinePlayer:" + username))
	sum[6] = (sum[6] & 0x0f) | 0x30
	sum[8] = (sum[8] & 0x3f) | 0x80
	hexID := hex.EncodeToString(sum[:])
	return hexID[0:8] + "-" + hexID[8:12] + "-" + hexID[12:16] + "-" + hexID[16:20] + "-" + hexID[20:32]
}

func removeDemoFlag(args []string) []string {
	out := make([]string, 0, len(args))
	for _, arg := range args {
		if arg == "--demo" || strings.HasPrefix(arg, "--demo=") { continue }
		out = append(out, arg)
	}
	return out
}

func appendOptionIfMissing(args []string, option, value string) []string {
	for _, arg := range args {
		if arg == option || strings.HasPrefix(arg, option+"=") {
			return args
		}
	}
	return append(args, option, value)
}

func launch(v Version,jar,dir string)error{
	mc:=filepath.Join(dir,".minecraft");if custom:=os.Getenv("PLUTANA_GAME_DIR");custom!=""{mc=custom};os.MkdirAll(mc,0755);loadVerificationCache(mc);fmt.Println("\nPreparing Minecraft libraries and assets...");fmt.Println("  Live per-file progress is displayed; verified files are reused on later launches.")
	fmt.Println("\n[1/2] Checking Minecraft assets");if e:=ensureAssets(v,mc);e!=nil{return fmt.Errorf("assets setup: %w",e)}
	cp,natives,e:=setupLibraries(v,mc,jar);if e!=nil{return e};if e:=saveVerificationCache();e!=nil{fmt.Println("Note: could not save fast verification cache:",e)}
	// Accept a runtime extracted directly into portable-java or in a child folder.
	portableCandidates:=[]string{
		filepath.Join(dir,"portable-java","bin","java.exe"),
		filepath.Join(dir,"portable-java","jdk8u514-b01-jre","bin","java.exe"),
	}
	if matches,_:=filepath.Glob(filepath.Join(dir,"portable-java","*","bin","java.exe"));len(matches)>0 { portableCandidates=append(portableCandidates,matches...) }
	java:="java.exe"
	if custom:=os.Getenv("PLUTANA_JAVA_PATH");custom!=""{java=custom}else if os.Getenv("PLUTANA_USE_PORTABLE")!="0" {
		for _,candidate:=range portableCandidates { if _,e:=os.Stat(candidate);e==nil { java=candidate;break } }
	}
	user:=os.Getenv("PLUTANA_USERNAME");if user==""{user="Player"}
	assetID:=v.Assets;if assetID==""{assetID=v.AssetIndex.ID}
	repl:=strings.NewReplacer("${auth_player_name}",user,"${version_name}",v.ID,"${game_directory}",mc,"${assets_root}",filepath.Join(mc,"assets"),"${assets_index_name}",assetID,"${auth_uuid}",offlineUUID(user),"${auth_access_token}","0","${user_type}","legacy","${version_type}",v.Type,"${user_properties}","{}","${clientid}","","${auth_xuid}","")
	maxMemory:=os.Getenv("PLUTANA_MEMORY");if _,err:=strconv.Atoi(maxMemory);err!=nil||maxMemory==""{maxMemory="3"};jvm:=[]string{"-Xms512M","-Xmx"+maxMemory+"G","-Djava.library.path="+natives,"-cp",cp}
	if len(v.Arguments.JVM)>0{jvm=append([]string{},rawArgs(v.Arguments.JVM)...);for i:=range jvm{jvm[i]=repl.Replace(jvm[i])};jvm=append(jvm,"-Djava.library.path="+natives,"-cp",cp)}
	game:=[]string{}
	if len(v.Arguments.Game)>0{game=rawArgs(v.Arguments.Game)}else if v.MinecraftArguments!=""{game=strings.Fields(v.MinecraftArguments)}
	for i:=range game{game[i]=repl.Replace(game[i])}
	// Version manifests already provide many of these options. Add only missing
	// options so joptsimple never receives duplicate single-value flags.
	game=appendOptionIfMissing(game,"--username",user)
	game=appendOptionIfMissing(game,"--version",v.ID)
	game=appendOptionIfMissing(game,"--gameDir",mc)
	game=appendOptionIfMissing(game,"--assetsDir",filepath.Join(mc,"assets"))
	game=appendOptionIfMissing(game,"--assetIndex",assetID)
	game=removeDemoFlag(game)
	game=appendOptionIfMissing(game,"--uuid",offlineUUID(user))
	game=appendOptionIfMissing(game,"--accessToken","0")
	game=appendOptionIfMissing(game,"--userType","legacy")
	args:=append(jvm,v.MainClass);args=append(args,game...)
	fmt.Println("\nAll required files are ready.");fmt.Println("Launching "+v.ID+" with "+java+" ...")
	logPath:=filepath.Join(dir,"plutana-launch.log")
	logFile,logErr:=os.Create(logPath);if logErr!=nil{return fmt.Errorf("could not create launch log: %w",logErr)}
	defer logFile.Close()
	cmd:=exec.Command(java,args...);cmd.Dir=mc;cmd.Stdout=io.MultiWriter(os.Stdout,logFile);cmd.Stderr=io.MultiWriter(os.Stderr,logFile);cmd.Stdin=os.Stdin
	if e:=cmd.Run();e!=nil {
		fmt.Println("\n--- Java launch diagnostics ---")
		if data,re:=os.ReadFile(logPath);re==nil&&len(data)>0 { fmt.Println(string(data)) } else { fmt.Println("Java produced no console output.") }
		fmt.Println("--- End diagnostics ---")
		if exit,ok:=e.(*exec.ExitError);ok{return fmt.Errorf("Minecraft exited with code %d. Full log: %s",exit.ExitCode(),logPath)}
		return fmt.Errorf("could not start Java: %w. Log: %s",e,logPath)
	}
	return nil
}
func portableJava(dir string)error{
	url:="https://api.adoptium.net/v3/binary/latest/8/ga/windows/x64/jre/hotspot/normal/eclipse"
	dst:=filepath.Join(dir,"portable-java","jdk8u514-b01-jre");os.MkdirAll(dst,0755);zipPath:=filepath.Join(dir,"portable-java.zip")
	fmt.Println("Downloading portable Eclipse Temurin Java 8 (Windows x64)...")
	if e:=download(url,zipPath,"");e!=nil{return e}
	z,e:=zip.OpenReader(zipPath);if e!=nil{return e};defer z.Close()
	for _,f:=range z.File{n:=filepath.ToSlash(f.Name);if strings.Contains(n,".."){continue};parts:=strings.SplitN(n,"/",2);if len(parts)<2||parts[1]==""{continue};rel:=filepath.FromSlash(parts[1]);out:=filepath.Join(dst,rel);if f.FileInfo().IsDir(){os.MkdirAll(out,0755);continue};os.MkdirAll(filepath.Dir(out),0755);in,e:=f.Open();if e!=nil{return e};o,e:=os.Create(out);if e!=nil{in.Close();return e};_,e=io.Copy(o,in);o.Close();in.Close();if e!=nil{return e}}
	os.Remove(zipPath);if _,e=os.Stat(filepath.Join(dst,"bin","javaw.exe"));e!=nil{if _,e2:=os.Stat(filepath.Join(dst,"bin","java.exe"));e2!=nil{return errors.New("Java archive extracted, but bin/javaw.exe and bin/java.exe were not found")}};fmt.Println("Portable Java installed in ./portable-java/jdk8u514-b01-jre");return nil
}
func pause(){fmt.Println("\nPress Enter to continue...");bufio.NewReader(os.Stdin).ReadString('\n')}
func main(){
	if runtime.GOOS!="windows"{fmt.Println("Plutana Launcher is currently built for Windows.");if os.Getenv("PLUTANA_GUI_MODE")==""{pause()};return}
	dir:=rootDir();versionDir:=os.Getenv("PLUTANA_VERSION_DIR");if versionDir==""{versionDir=dir};v,jar,verErr:=readVersion(versionDir)
	if len(os.Args)>1{switch os.Args[1]{case "--check":if verErr!=nil{fmt.Fprintln(os.Stderr,verErr);os.Exit(2)};fmt.Println("Client JAR and matching JSON found:",v.ID);return;case "--launch":if verErr!=nil{fmt.Fprintln(os.Stderr,verErr);os.Exit(2)};if e:=launch(v,jar,dir);e!=nil{fmt.Fprintln(os.Stderr,"Launch error:",e);os.Exit(1)};return;case "--install-java":if e:=portableJava(dir);e!=nil{fmt.Fprintln(os.Stderr,e);os.Exit(1)};return}}
	reader:=bufio.NewReader(os.Stdin)
	for{fmt.Print("\n\033[H\033[2J");fmt.Println("╔══════════════════════════════════════════════╗");fmt.Println("║              PLUTANA  LAUNCHER               ║");fmt.Println("║                MINECRAFT 1.16.5              ║");fmt.Println("╚══════════════════════════════════════════════╝")
		if verErr==nil{fmt.Printf("  Client   %s\n  JAR      %s\n  JSON     %s.json\n",v.ID,filepath.Base(jar),v.ID)}else{fmt.Println("  Client   NOT READY — "+verErr.Error())}
		java:="System Java";if _,e:=os.Stat(filepath.Join(dir,"portable-java","bin","java.exe"));e==nil{java="Portable Java (./portable-java)"}else if matches,_:=filepath.Glob(filepath.Join(dir,"portable-java","*","bin","java.exe"));len(matches)>0{java="Portable Java ("+filepath.Base(filepath.Dir(filepath.Dir(matches[0])))+")"};fmt.Println("  Runtime  "+java)
		fmt.Println("\n  [1] Launch client\n  [2] Install / update portable Java 8\n  [3] Open game data folder\n  [4] Check client files\n  [5] Exit");fmt.Print("\n  Select: ")
		line,_:=reader.ReadString('\n');switch strings.TrimSpace(line){
		case "1":if verErr!=nil{fmt.Println(verErr)}else if e:=launch(v,jar,dir);e!=nil{fmt.Println("Launch error:",e)};pause()
		case "2":if e:=portableJava(dir);e!=nil{fmt.Println("Java install error:",e)};pause()
		case "3":p:=filepath.Join(dir,".minecraft");os.MkdirAll(p,0755);exec.Command("explorer",p).Start()
		case "4":v,jar,verErr=readVersion(dir);if verErr==nil{fmt.Println("Client JAR and matching JSON found.")}else{fmt.Println(verErr)};pause()
		case "5":return
		default:fmt.Println("Choose 1–5.");time.Sleep(900*time.Millisecond)
		}
	}
}

