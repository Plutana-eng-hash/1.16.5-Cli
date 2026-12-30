package com.plutana.build;

import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.*;
import java.util.*;
import java.util.regex.*;

/** Java 8 replacement for patch_enable_lan_multiplayer.py. */
public final class EnableMultiplayer {
    private static final String[] METHODS = {"allowsMultiplayer","isMultiplayerEnabled","func_238216_r_","method_29043","s"};
    private static final String[] FIELDS = {"enableChat","onlineChatEnabled","allowsChat","field_25034","field_238176_af_"};

    private static String read(Path p) throws IOException {
        return new String(Files.readAllBytes(p), StandardCharsets.UTF_8);
    }
    private static void write(Path p, String s) throws IOException {
        Files.write(p, s.getBytes(StandardCharsets.UTF_8));
    }
    private static List<Path> find(Path root, String name) throws IOException {
        List<Path> out = new ArrayList<Path>();
        try (java.util.stream.Stream<Path> stream = Files.walk(root)) {
            stream.filter(p -> p.getFileName().toString().equals(name)).forEach(out::add);
        }
        return out;
    }
    private static Path exactlyOne(List<Path> paths, String what) {
        if (paths.size()!=1) throw new IllegalStateException("Expected exactly one "+what+", found "+paths.size());
        return paths.get(0);
    }
    private static int[] bodyBounds(String s, int matchEnd, String label) {
        int open=s.indexOf('{',matchEnd);
        if(open<0) throw new IllegalStateException("No body for "+label);
        int depth=0; boolean str=false, chr=false, esc=false, line=false, block=false;
        for(int i=open;i<s.length();i++){
            char c=s.charAt(i), n=i+1<s.length()?s.charAt(i+1):'\0';
            if(line){if(c=='\n')line=false;continue;}
            if(block){if(c=='*'&&n=='/'){block=false;i++;}continue;}
            if(str||chr){
                if(esc){esc=false;continue;}
                if(c=='\\'){esc=true;continue;}
                if(str&&c=='"')str=false;
                else if(chr&&c=='\\'')chr=false;
                continue;
            }
            if(c=='/'&&n=='/'){line=true;i++;continue;}
            if(c=='/'&&n=='*'){block=true;i++;continue;}
            if(c=='"'){str=true;continue;}
            if(c=='\\''){chr=true;continue;}
            if(c=='{')depth++;
            else if(c=='}'&&--depth==0)return new int[]{open,i};
        }
        throw new IllegalStateException("Unclosed body for "+label);
    }
    private static Pattern alternatives(String[] names, String prefix, String suffix) {
        StringJoiner j=new StringJoiner("|");
        for(String n:names)j.add(Pattern.quote(n));
        return Pattern.compile(prefix+"(?:"+j+")"+suffix);
    }
    private static String forceTrue(Path path, String[] names) throws IOException {
        String s=read(path);
        Pattern p=alternatives(names,"\\b(?:public|protected|private)\\s+boolean\\s+","\\s*\\(\\s*\\)");
        Matcher m=p.matcher(s); List<Matcher> found=new ArrayList<Matcher>();
        while(m.find()) found.add(m.toMatchResult()==null?null:m);
        if(found.size()!=1)throw new IllegalStateException("Expected exactly one multiplayer permission method in "+path+", found "+found.size());
        Matcher method=found.get(0); int[] b=bodyBounds(s,method.end(),method.group());
        String body=s.substring(b[0]+1,b[1]);
        if(!Pattern.compile("\\breturn\\s+true\\s*;").matcher(body).find()){
            s=s.substring(0,b[0]+1)+"\n        return true;\n    "+s.substring(b[1]);
            write(path,s);
        }
        return s;
    }
    private static String forceChatField(Path path) throws IOException {
        String s=read(path); List<String> declarations=new ArrayList<String>();
        for(String f:FIELDS){
            Matcher m=Pattern.compile("\\b(?:private|protected|public)\\s+(?:(?:static|final|volatile)\\s+)*boolean\\s+"+Pattern.quote(f)+"\\s*;").matcher(s);
            while(m.find())declarations.add(f);
        }
        if(declarations.size()!=1)throw new IllegalStateException("Expected one mapped online-chat boolean field, found "+declarations.size());
        String field=declarations.get(0);
        Matcher a=Pattern.compile("\\b(?:this\\s*\\.\\s*)?"+Pattern.quote(field)+"\\s*=\\s*([^;]+);").matcher(s);
        if(!a.find())throw new IllegalStateException("No initializer assignment for "+field);
        int start=a.start(1),end=a.end(1);
        if(a.find())throw new IllegalStateException("Ambiguous initializer assignments for "+field);
        if(!s.substring(start,end).trim().equals("true")){
            s=s.substring(0,start)+"true"+s.substring(end);write(path,s);
        }
        return s;
    }
    private static void unlockMenu(Path path) throws IOException {
        String s=read(path);
        Matcher m=Pattern.compile("(?:private|protected|public)\\s+void\\s+addSingleplayerMultiplayerButtons\\s*\\([^)]*\\)").matcher(s);
        if(!m.find())throw new IllegalStateException("Missing MainMenuScreen multiplayer button method");
        int[] b=bodyBounds(s,m.end(),"multiplayer button method");
        String body=s.substring(b[0],b[1]+1);
        Matcher flags=Pattern.compile("\\.active\\s*=\\s*flag\\s*;").matcher(body);
        List<Integer> starts=new ArrayList<Integer>();
        while(flags.find())starts.add(flags.start());
        if(starts.size()==2){
            int at=starts.get(0); body=body.substring(0,at)+".active = true;"+body.substring(flags.reset().find()?0:0); // replaced below
            Matcher second=Pattern.compile("\\.active\\s*=\\s*flag\\s*;").matcher(s.substring(b[0],b[1]+1));
            if(second.find()){int a=second.start();body=s.substring(b[0],b[1]+1);body=body.substring(0,a)+".active = true;"+body.substring(second.end());}
            s=s.substring(0,b[0])+body+s.substring(b[1]+1);write(path,s);
        } else if(!body.contains(".active = true;")) {
            throw new IllegalStateException("Could not identify separate multiplayer and Realms button gates");
        }
    }
    public static void main(String[] args) throws Exception {
        Path root=Paths.get(args.length>0?args[0]:"mcp/src/main/java");
        Path menu=exactlyOne(find(root,"MainMenuScreen.java"),"MainMenuScreen.java");
        unlockMenu(menu);
        List<Path> games=new ArrayList<Path>();
        for(Path p:find(root,"Minecraft.java"))if(p.getParent().getFileName().toString().equals("client"))games.add(p);
        Path minecraft=exactlyOne(games,"net.minecraft.client.Minecraft.java");
        forceTrue(minecraft,METHODS);
        forceChatField(minecraft);
        System.out.println("Java patcher enabled multiplayer and online chat; Realms remains account-gated.");
    }
}
