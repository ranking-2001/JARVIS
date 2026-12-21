package es.azulones.jarvismobile;

import java.net.*;
import java.util.*;
import java.nio.charset.StandardCharsets;
import javax.crypto.Mac;
import javax.crypto.spec.SecretKeySpec;
import java.security.*;

public final class Wake {
    private static final SecureRandom rng = new SecureRandom();
    public static String mac(String value) {
        String s=value.trim().replace(":","").replace("-","").toUpperCase(Locale.ROOT);
        if(!s.matches("[0-9A-F]{12}") || s.equals("000000000000") || (Integer.parseInt(s.substring(0,2),16)&1)!=0)
            throw new IllegalArgumentException("Revisa la MAC Wi-Fi del Acer.");
        return s;
    }
    public static byte[] packet(String value) {
        String s=mac(value);
        byte[] out=new byte[102];
        Arrays.fill(out,0,6,(byte)255);
        for(int i=0;i<96;i++){
            int p=(i%6)*2;
            out[i+6]=(byte)Integer.parseInt(s.substring(p,p+2),16);
        }
        return out;
    }
    public static InetAddress broadcast(InetAddress addr,int bits) throws Exception {
        byte[] a=addr.getAddress();
        if(a.length!=4 || !addr.isSiteLocalAddress() || bits<8 || bits>30)
            throw new IllegalArgumentException("Se necesita una red Wi-Fi doméstica IPv4.");
        for(int i=bits;i<32;i++) a[i/8]|=(byte)(128>>(i%8));
        return InetAddress.getByAddress(a);
    }
    public static InetAddress host(String s) throws Exception {
        if(!s.matches("([0-9]{1,3}\\.){3}[0-9]{1,3}")) throw new IllegalArgumentException("Usa una IPv4 privada.");
        InetAddress ip=InetAddress.getByName(s);
        byte[] b=ip.getAddress();
        if(!ip.isSiteLocalAddress() && !(b[0]==100 && (b[1]&192)==64))
            throw new IllegalArgumentException("Solo se admite una IP privada o de la VPN.");
        return ip;
    }
    static String sign(String key,String text) throws Exception {
        if(!key.matches("[a-f0-9]{64}")) throw new IllegalArgumentException("Revisa la clave del agente.");
        Mac m=Mac.getInstance("HmacSHA256");
        m.init(new SecretKeySpec(key.getBytes(StandardCharsets.US_ASCII),"HmacSHA256"));
        return Base64.getEncoder().encodeToString(m.doFinal(text.getBytes(StandardCharsets.US_ASCII)));
    }
    private static String exchange(DatagramSocket socket,String key,String msg) throws Exception {
        byte[] b=(msg+" "+sign(key,msg)).getBytes(StandardCharsets.US_ASCII);
        socket.send(new DatagramPacket(b,b.length));
        DatagramPacket r=new DatagramPacket(new byte[256],256);
        socket.receive(r);
        String line=new String(r.getData(),0,r.getLength(),StandardCharsets.US_ASCII);
        int i=line.lastIndexOf(' ');
        if(i<1 || !MessageDigest.isEqual(sign(key,line.substring(0,i)).getBytes(StandardCharsets.US_ASCII),
                line.substring(i+1).getBytes(StandardCharsets.US_ASCII))) throw new SecurityException();
        return line.substring(0,i);
    }
    public static boolean request(String ip,int port,String key,String value,boolean relay) throws Exception {
        return exchangeWith(host(ip),port,key,value,relay);
    }
    static boolean exchangeWith(InetAddress address,int port,String key,String value,boolean relay) throws Exception {
        byte[] n=new byte[16]; rng.nextBytes(n);
        String id=Base64.getEncoder().encodeToString(n)+" "+mac(value);
        try(DatagramSocket s=new DatagramSocket()){
            s.connect(address,port);
            s.setSoTimeout(1800);
            String challenge=exchange(s,key,"hello "+id);
            if(!challenge.startsWith("nonce "+id+" ")) throw new SecurityException();
            String ticket=challenge.substring(6);
            return exchange(s,key,(relay?"wake ":"status ")+ticket).equals((relay?"sent ":"online ")+ticket);
        }
    }
}
