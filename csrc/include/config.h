/* Minimal config for macOS / clang */
#ifndef __CONFIG_H
#define __CONFIG_H

#ifdef __cplusplus
# define BEGIN_C_DECLS  extern "C" {
# define END_C_DECLS    }
#else
# define BEGIN_C_DECLS
# define END_C_DECLS
#endif

#define OP_VERSION_MAJOR 1
#define OP_VERSION_MINOR 0
#define OP_VERSION_MICRO 0
#define OP_VERSION_STRING "1.0.0"
#define OP_VERSION_ENCODE(a,b,c) (((a)*10000)+((b)*100)+(c))
#define OP_VERSION OP_VERSION_ENCODE(OP_VERSION_MAJOR,OP_VERSION_MINOR,OP_VERSION_MICRO)

/* Jelöld, hogy saját build (néhány #ifdef használja) */
#define BUILD
/* macOS-t UNIX-ként kezelik a kódban */
#define XP_UNIX
#define HAVE_STD_SWAP

/* GCC/Clang attribútumok */
#if !defined(__GNUC__)
# define __attribute__(x)
# define __builtin_expect(exp,c)
#endif

#define OP_PRINTF(n,m)    __attribute__ ((__format__(__printf__,n,m)))
#define OP_LIKELY(expr)   __builtin_expect(!!(expr),1)
#define OP_UNLIKELY(expr) __builtin_expect(!!(expr),0)
#define OP_EXPECT(expr,v) __builtin_expect(expr,v)

/* Export láthatóság – macOS (Clang) */
#if defined(__APPLE__)
# define OP_EXPORT __attribute__ ((visibility("default")))
# define OP_HIDDEN __attribute__ ((visibility("hidden")))
#else
# define OP_EXPORT
# define OP_HIDDEN
#endif

/* Debug esetén a projekt több meta-makrót tilt; hagyhatod így is */
// #if defined(DEBUG)
// # define NO_METAPROGS
// #endif

#endif /* __CONFIG_H */